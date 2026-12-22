from collections.abc import Mapping
import json
import logging
import os
import glob

logger = logging.getLogger(__name__)


class ResolverRegistry:
    def __init__(self, base_dir):
        self.base_dir = base_dir
        self.registry = {}
        self.load_errors = []
        self.build_registry()

    def build_registry(self):
        """
        Dynamically scans all service structure JSON files to compile
        the list of allowed logic resolvers for each structure ID,
        splitting colliding structure_* IDs by their source structure file.
        """
        struct_files = sorted(glob.glob(os.path.join(self.base_dir, "json_db", "01*_struct_*.json")))

        all_structures = {}
        scoped_structures = {}
        for filepath in struct_files:
            file_key = os.path.basename(filepath)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    structs = data.get("structures", {})
                    for sid, sdata in structs.items():
                        all_structures[sid] = sdata
                        scoped_structures[(file_key, sid)] = sdata
            except (OSError, json.JSONDecodeError) as exc:
                logger.error("Failed to load service structure %s: %s", filepath, exc, exc_info=True)
                self.load_errors.append({
                    "component": "ResolverRegistry.build_registry",
                    "path": filepath,
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                })

        # Load components from 00_components.json
        self.components = {}
        comp_file = os.path.join(self.base_dir, "json_db", "00_components.json")
        if os.path.exists(comp_file):
            try:
                with open(comp_file, 'r', encoding='utf-8') as f:
                    cdata = json.load(f)
                    self.components = cdata.get("components", {})
                    # Also unwrap keys starting with components, but do not overwrite real ones with stubs
                    for k, v in cdata.items():
                        if k.startswith("components."):
                            name = k.split("components.", 1)[1]
                            if name not in self.components or (isinstance(v, Mapping) and not v.get("_stub")):
                                self.components[name] = v
            except (OSError, json.JSONDecodeError) as exc:
                logger.error("Failed to load components file %s: %s", comp_file, exc, exc_info=True)
                self.load_errors.append({
                    "component": "ResolverRegistry.build_registry.components",
                    "path": comp_file,
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                })

        # Recursively resolve permitted functions per (file_key, structure_id) and union per structure_id
        self.scoped_registry = {}
        self.registry = {}
        for (file_key, sid) in scoped_structures:
            allowed_set = self._resolve_allowed_resolvers(
                sid, all_structures, scoped_structures=scoped_structures, file_key=file_key
            )
            self.scoped_registry[(file_key, sid)] = allowed_set
            self.registry.setdefault(sid, set()).update(allowed_set)

    def _resolve_allowed_resolvers(self, sid, all_structures, visited=None, scoped_structures=None, file_key=None):
        if visited is None:
            visited = set()

        visit_key = (file_key, sid) if (scoped_structures is not None and file_key is not None) else sid
        if visit_key in visited:
            return set()
        visited.add(visit_key)

        allowed = set()
        if scoped_structures is not None and file_key is not None and (file_key, sid) in scoped_structures:
            sdata = scoped_structures[(file_key, sid)]
        else:
            sdata = all_structures.get(sid, {})

        # 1. Handle inherits_from (recursive inheritance resolution)
        parent = sdata.get("inherits_from")
        if parent and (parent in all_structures or (scoped_structures and file_key and (file_key, parent) in scoped_structures)):
            allowed.update(
                self._resolve_allowed_resolvers(
                    parent, all_structures, visited, scoped_structures=scoped_structures, file_key=file_key
                )
            )
            
        # Helper to extract resolver functions
        def extract_funcs(item):
            funcs = set()
            if not isinstance(item, Mapping):
                return funcs
                
            objs_to_check = [item]
            content = item.get("content")
            if isinstance(content, Mapping):
                objs_to_check.append(content)
                
            for obj in objs_to_check:
                if obj.get("type") == "variable_logic":
                    logic = obj.get("logic", {})
                    if isinstance(logic, Mapping) and "function" in logic:
                        funcs.add(logic["function"])
                elif obj.get("type") == "generator":
                    gen_method = obj.get("generator_method")
                    resolver_mapping = {
                        "generate_stichera_sequence": "resolve_vespers_stichera",
                        "generate_antiphons": "resolve_liturgy_antiphons",
                        "generate_hour_troparia": "resolve_hours_collision"
                    }
                    mapped_func = resolver_mapping.get(gen_method)
                    if mapped_func:
                        funcs.add(mapped_func)
                
                # Check nested components
                if "components" in obj:
                    for comp in obj["components"]:
                        funcs.update(extract_funcs(comp))

                # Check conditional content
                tc = obj.get("true_content")
                if tc:
                    funcs.update(extract_funcs(tc))
                fc = obj.get("false_content")
                if fc:
                    funcs.update(extract_funcs(fc))
                        
            # Check nested sequences
            for seq_item in item.get("sequence", []):
                funcs.update(extract_funcs(seq_item))
                
            # Check overrides within sequence items
            for ov in item.get("overrides", []):
                new_comp = ov.get("new_component", {})
                if new_comp:
                    funcs.update(extract_funcs(new_comp))
                    
            return funcs

        # Helper to check linked structures, component refs, and structure refs
        def check_relations(item):
            links = set()
            comp_refs = set()
            struct_refs = set()
            if not isinstance(item, Mapping):
                return links, comp_refs, struct_refs
                
            objs_to_check = [item]
            content = item.get("content")
            if isinstance(content, Mapping):
                objs_to_check.append(content)
                
            for obj in objs_to_check:
                typ = obj.get("type")
                if typ == "link":
                    tid = obj.get("target_id")
                    if tid:
                        links.add(tid)
                elif typ == "component_ref":
                    ref_key = obj.get("ref_key")
                    if ref_key:
                        name = ref_key
                        if name.startswith("components."):
                            name = name.split("components.", 1)[1]
                        comp_refs.add(name)
                elif typ == "structure_ref":
                    root_id = obj.get("root_id")
                    if root_id:
                        struct_refs.add(root_id)
                        
                if "components" in obj:
                    for comp in obj["components"]:
                        l, c, s = check_relations(comp)
                        links.update(l)
                        comp_refs.update(c)
                        struct_refs.update(s)

                # Check conditional blocks
                tc = obj.get("true_content")
                if tc:
                    l, c, s = check_relations(tc)
                    links.update(l)
                    comp_refs.update(c)
                    struct_refs.update(s)
                fc = obj.get("false_content")
                if fc:
                    l, c, s = check_relations(fc)
                    links.update(l)
                    comp_refs.update(c)
                    struct_refs.update(s)
                        
            for seq_item in item.get("sequence", []):
                l, c, s = check_relations(seq_item)
                links.update(l)
                comp_refs.update(c)
                struct_refs.update(s)
                
            for ov in item.get("overrides", []):
                new_comp = ov.get("new_component", {})
                if new_comp:
                    l, c, s = check_relations(new_comp)
                    links.update(l)
                    comp_refs.update(c)
                    struct_refs.update(s)
                    
            return links, comp_refs, struct_refs

        # 2. Scan standard sequence for resolvers and relations
        linked_sids = set()
        comp_names = set()
        struct_sids = set()
        for item in sdata.get("sequence", []):
            allowed.update(extract_funcs(item))
            l, c, s = check_relations(item)
            linked_sids.update(l)
            comp_names.update(c)
            struct_sids.update(s)
            
        # 3. Scan root-level overrides for resolvers and relations
        for override in sdata.get("overrides", []):
            allowed.update(extract_funcs(override))
            l, c, s = check_relations(override)
            linked_sids.update(l)
            comp_names.update(c)
            struct_sids.update(s)
            new_comp = override.get("new_component", {})
            if new_comp:
                allowed.update(extract_funcs(new_comp))
                l, c, s = check_relations(new_comp)
                linked_sids.update(l)
                comp_names.update(c)
                struct_sids.update(s)

        # Helper to resolve all resolvers from a set of component names recursively
        def resolve_components(names, visited_comps=None):
            if visited_comps is None:
                visited_comps = set()
            funcs = set()
            for cname in names:
                if cname in visited_comps:
                    continue
                visited_comps.add(cname)
                comp_data = self.components.get(cname, {})
                if comp_data:
                    funcs.update(extract_funcs(comp_data))
                    l, c, s = check_relations(comp_data)
                    funcs.update(resolve_components(c, visited_comps))
                    linked_sids.update(l)
                    struct_sids.update(s)
            return funcs

        allowed.update(resolve_components(comp_names))
            
        # 4. Recursively pull resolvers from referenced structures
        for struct_sid in struct_sids:
            if struct_sid in all_structures or (scoped_structures and file_key and (file_key, struct_sid) in scoped_structures):
                allowed.update(
                    self._resolve_allowed_resolvers(
                        struct_sid, all_structures, visited, scoped_structures=scoped_structures, file_key=file_key
                    )
                )

        # 5. Recursively pull resolvers from linked structures
        for linked_sid in linked_sids:
            if linked_sid in all_structures or (scoped_structures and file_key and (file_key, linked_sid) in scoped_structures):
                allowed.update(
                    self._resolve_allowed_resolvers(
                        linked_sid, all_structures, visited, scoped_structures=scoped_structures, file_key=file_key
                    )
                )
                
        return allowed

    def is_allowed(self, structure_id, func_name, structure_file=None):
        """
        Validates if func_name is legally allowed to execute under structure_id
        (scoped by structure_file when provided so colliding structure_* IDs stay isolated).
        """
        redirects = {
            "resolve_alleluia": "resolve_liturgy_alleluia",
            "resolve_megalynarion": "resolve_liturgy_megalynarion",
            "resolve_liturgy_readings_logic": "resolve_liturgy_readings",
            "resolve_megalynaria": "resolve_angelic_council"
        }
        actual_name = redirects.get(func_name, func_name)

        file_key = os.path.basename(structure_file) if structure_file else None
        if file_key and structure_id and (file_key, structure_id) in getattr(self, "scoped_registry", {}):
            allowed_set = self.scoped_registry[(file_key, structure_id)]
        elif not structure_id or structure_id not in self.registry:
            # If structure is not specified or unknown, bypass check
            return True
        else:
            allowed_set = self.registry[structure_id]
        
        # Universal helper checks and dismissals are always allowed
        common_allowed = {
            "check_day_range",
            "check_gospel_service",
            "check_litiya_trigger",
            "check_service_continuity",
            "check_service_type",
            "resolve_kathisma_choice",
            "resolve_canon_ode_troparion",
            "resolve_dismissal_universal",
            "resolve_side_door_state",
            "resolve_incense_blessing",
            "resolve_deacon_role",
            "resolve_concelebration_roles",
            "resolve_vespers_censing_sequence",
            "resolve_litya_procession",
            "resolve_artoklasia",
            "resolve_polyeleos_movement",
            "resolve_matins_gospel_censing",
            "resolve_proskomedia_vessels",
            "resolve_liturgy_entrances",
            "resolve_presanctified_transfer",
            "resolve_presanctified_censing",
            "resolve_monument_ceremonial_rubrics",
            "resolve_ceremonial_actor_realia_state",
            "resolve_vespers_ceremonial",
            "resolve_matins_ceremonial",
            "resolve_liturgy_ceremonial",
            "resolve_presanctified_ceremonial",
            "resolve_compline_ceremonial",
            "resolve_hours_ceremonial"
        }
        if actual_name in common_allowed:
            return True
            
        return actual_name in allowed_set
