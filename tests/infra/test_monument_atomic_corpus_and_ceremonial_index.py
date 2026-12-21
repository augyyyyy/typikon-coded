import os
import pytest
from ruthenian_engine import RuthenianEngine


@pytest.fixture(scope="module")
def engine():
    return RuthenianEngine(base_dir=".", paschalion="gregorian")


class TestMonumentAtomicCorpusAndCeremonialIndex:
    """
    Verification suite for:
      1. Hub registration and multi-index resolution over all 41 synchronized
         {monument_id}_atomic_corpus.json, 33 {monument_id}_propers_corpus.json,
         and 31 {monument_id}_podoben_grid.json deliverables.
      2. Exact retrieval by corpus_id, unit_class, unit_subtype (including
         COLLISION_MARKIAN_RULE, NOMOCANON_CANON_OR_DEGREE, SACRAMENTAL_CAUTELA,
         PASCHAL_ODE_EKTENIA_EXCLAMATION), podoben_id, and lxx_or_biblical_ref.
      3. Ceremonial State Machine indexing of euchological_and_rubrical_metadata.is_conditional,
         actors_referenced, and realia_referenced from RUBRIC_OR_STATUTE units across the
         7 Typikon/Synodal monuments and 3 Wave 3 Euchological/Horologion monuments.
    """

    EXPECTED_7_TYPIKON_SYNODAL = {
        "2010_lviv_typikon": "2010 Lviv Typikon",
        "1899_dolnytsky_typikon": "1899 Dolnytsky Typikon",
        "1901_mikita_typikon": "1901 Mikita Typikon",
        "1852_doskovsky_typikon": "1852 Doskovsky Typikon",
        "1888_violakis_typikon": "1888 Violakis Typikon",
        "1910_skaballanovich_typikon": "1910 Skaballanovich Typikon",
        "1891_lviv_synod": "1891 Lviv Synod",
    }

    EXPECTED_3_WAVE3_EUCHOLOGICAL_HOROLOGION = {
        "1491_krakow_fiol_horologion": "1491 Fiol Horologion",
        "1604_striatyn_balaban_liturgikon": "1604 Striatyn Liturgikon",
        "1606_striatyn_balaban_trebnyk": "1606 Striatyn Trebnyk",
    }

    def test_all_21_monument_corpora_registered_and_promoted(self, engine):
        registry = engine.list_registered_monument_corpora()
        assert len(registry) >= 41

        total_units = 0
        propers_count = 0
        podoben_count = 0

        for mid, meta in registry.items():
            atomic_rel = meta.get("atomic_corpus_path")
            assert atomic_rel, f"Missing atomic_corpus_path for {mid}"
            assert os.path.exists(atomic_rel), f"Promoted atomic corpus missing on disk: {atomic_rel}"
            total_units += meta.get("total_atomic_units", 0)

            propers_rel = meta.get("propers_corpus_path")
            assert meta.get("has_propers_corpus") is bool(propers_rel), f"has_propers_corpus mismatch on {mid}"
            if propers_rel:
                assert os.path.exists(propers_rel), f"Promoted propers corpus missing on disk: {propers_rel}"
                propers_count += 1

            podoben_rel = meta.get("podoben_grid_path")
            assert meta.get("has_podoben_grid") is bool(podoben_rel), f"has_podoben_grid mismatch on {mid}"
            if podoben_rel:
                assert os.path.exists(podoben_rel), f"Promoted podoben grid missing on disk: {podoben_rel}"
                podoben_count += 1

        assert total_units == 184023
        assert propers_count == 33
        assert podoben_count == 31

    def test_exact_corpus_id_and_alias_lookup(self, engine):
        # 1. Canonical corpus_id lookup on 2010 Lviv Typikon
        cid = "TYP.2010_LVIV_TYPIKON.C001.P0001.U001"
        unit = engine.get_monument_atomic_unit(cid)
        assert unit is not None
        assert unit["corpus_id"] == cid
        assert unit["monument_id"] == "2010_lviv_typikon"

        # 2. Shorthand {monument_id}:Pxxxx.Uxxx lookup
        unit_short = engine.get_monument_atomic_unit("2010_lviv_typikon:P0001.U001")
        assert unit_short is not None
        assert unit_short["corpus_id"] == cid

        # 3. engine.get_text() integration
        text_res = engine.get_text(cid)
        assert text_res is not None
        assert text_res["corpus_id"] == cid
        assert text_res["monument_id"] == "2010_lviv_typikon"
        assert text_res.get("content")

        # 4. Reconciled propers_corpus item_id alias lookup (including Gate 7D Octoechos & legacy v3.0.0 aliases)
        samohlasen_propers = engine.get_monument_propers_corpus("1895_lviv_octoechos")
        assert samohlasen_propers is not None
        assert engine.get_monument_propers_corpus("1902_lviv_samohlasen_tone1") is not None
        assert engine.get_monument_propers_corpus("1600_ostroryk_octoechos_tone1") is not None
        propers_list = samohlasen_propers.get("propers", [])
        assert len(propers_list) > 0
        first_item = propers_list[0]
        cid_val = first_item.get("atomic_corpus_id") or first_item.get("corpus_id")
        assert cid_val
        assert first_item.get("stamford_slug_suffix")
        assert first_item.get("provenance", {}).get("source_sha256")

        lookup_key = first_item.get("item_id") or first_item.get("dot_alias") or cid_val
        resolved_from_item_id = engine.get_monument_atomic_unit(lookup_key)
        assert resolved_from_item_id is not None
        assert resolved_from_item_id["corpus_id"] == cid_val

    def test_query_by_all_5_unit_classes(self, engine):
        expected_class_minimums = {
            "PROPER_HYMN": 79000,
            "SACERDOTAL_PRAYER": 700,
            "LITANY_OR_DIALOGUE": 3000,
            "FIXED_ORDINARY_OR_LECTION": 17000,
            "RUBRIC_OR_STATUTE": 73000,
        }
        idx = engine._ensure_monument_corpus_index()
        for u_class, min_count in expected_class_minimums.items():
            all_ids = idx["by_class"].get(u_class, [])
            assert len(all_ids) >= min_count, f"Expected >= {min_count} for {u_class}, got {len(all_ids)}"

            sample_units = engine.query_monument_atomic_units(unit_class=u_class, limit=5)
            assert len(sample_units) == 5
            for u in sample_units:
                assert u["unit_class"] == u_class

    def test_query_by_all_4_required_special_subtypes(self, engine):
        required_subtypes = {
            "COLLISION_MARKIAN_RULE": 38,
            "NOMOCANON_CANON_OR_DEGREE": 20,
            "SACRAMENTAL_CAUTELA": 36,
            "PASCHAL_ODE_EKTENIA_EXCLAMATION": 15,
        }
        for subtype, expected_count in required_subtypes.items():
            units = engine.query_monument_atomic_units(unit_subtype=subtype)
            assert len(units) == expected_count, (
                f"Subtype {subtype}: expected {expected_count} units, got {len(units)}"
            )
            for u in units:
                assert u["unit_subtype"] == subtype

        # Verify COLLISION_MARKIAN_RULE includes Typikon & Liturgikon monuments (1888 Violakis, 1852 Doskovsky, 1899 Dolnytsky, 1604 Striatyn)
        collision_mids = {
            u["monument_id"]
            for u in engine.query_monument_atomic_units(unit_subtype="COLLISION_MARKIAN_RULE")
        }
        assert "1888_violakis_typikon" in collision_mids
        assert "1852_doskovsky_typikon" in collision_mids
        assert "1604_striatyn_balaban_liturgikon" in collision_mids
        assert "1899_dolnytsky_typikon" in collision_mids

        # Verify SACRAMENTAL_CAUTELA includes 1604 Striatyn Liturgikon and 1606 Striatyn Trebnyk
        cautela_mids = {
            u["monument_id"]
            for u in engine.query_monument_atomic_units(unit_subtype="SACRAMENTAL_CAUTELA")
        }
        assert "1604_striatyn_balaban_liturgikon" in cautela_mids
        assert "1606_striatyn_balaban_trebnyk" in cautela_mids

    def test_query_by_podoben_id_and_biblical_ref(self, engine):
        idx = engine._ensure_monument_corpus_index()
        assert len(idx["by_podoben"]) >= 65
        assert len(idx["podoben_models"]) >= 154

        # Query a specific podoben_id (e.g. POD.T1.NEBESNYCH_CYNIV or first indexed podoben)
        sample_pid = "POD.T1.NEBESNYCH_CYNIV" if "POD.T1.NEBESNYCH_CYNIV" in idx["by_podoben"] else next(iter(idx["by_podoben"]))
        pod_units = engine.query_monument_atomic_units(podoben_id=sample_pid, limit=10)
        assert len(pod_units) > 0
        for u in pod_units:
            assert u.get("hymnographic_metadata", {}).get("podoben_id") == sample_pid

        pod_model = engine.resolve_podoben_model(sample_pid)
        assert pod_model is not None
        assert pod_model["podoben_id"] == sample_pid
        assert pod_model["total_matching_hymn_units"] >= len(pod_units)

        # Query by lxx_or_biblical_ref
        ps50_units = engine.query_monument_atomic_units(lxx_or_biblical_ref="Ps 50", limit=15)
        assert len(ps50_units) > 0
        for u in ps50_units:
            ref = u.get("euchological_and_rubrical_metadata", {}).get("lxx_or_biblical_ref", "")
            assert "ps 50" in str(ref).replace(".", "").lower()

    def test_10_monument_ceremonial_state_machine_index(self, engine):
        cer_idx = engine.get_ceremonial_monument_index()
        assert cer_idx is not None

        summary = cer_idx.get("summary", {})
        assert summary["ceremonial_target_monuments"] == 10
        assert summary["target_rubric_or_statute_units"] == 38286
        assert summary["target_is_conditional_units"] == 1822
        assert summary["target_units_with_actors_referenced"] == 5261
        assert summary["target_units_with_realia_referenced"] == 4776

        sm = cer_idx.get("ceremonial_state_machine", {})
        by_monument = sm.get("by_monument", {})

        # Verify all 7 Typikon/Synodal monuments
        for mid, expected_label in self.EXPECTED_7_TYPIKON_SYNODAL.items():
            assert mid in by_monument, f"Missing Typikon/Synodal monument {mid} in ceremonial state machine"
            mdata = by_monument[mid]
            assert mdata["label"] == expected_label
            assert mdata["group"] == "typikon_synodal"
            assert mdata["rubric_or_statute_count"] > 0
            assert mdata["is_conditional_count"] > 0
            assert len(mdata["actors_index"]) > 0
            assert len(mdata["realia_index"]) > 0

        # Verify all 3 Wave 3 Euchological/Horologion monuments
        for mid, expected_label in self.EXPECTED_3_WAVE3_EUCHOLOGICAL_HOROLOGION.items():
            assert mid in by_monument, f"Missing Wave 3 monument {mid} in ceremonial state machine"
            mdata = by_monument[mid]
            assert mdata["label"] == expected_label
            assert mdata["group"] == "wave3_euchological_horologion"
            assert mdata["rubric_or_statute_count"] > 0
            assert mdata["is_conditional_count"] > 0
            assert len(mdata["actors_index"]) > 0
            assert len(mdata["realia_index"]) > 0

    def test_resolve_monument_ceremonial_rubrics_queries(self, engine):
        # 1. Query conditional RUBRIC_OR_STATUTE units involving Priest + Chalice across all 10 monuments
        res = engine.resolve_monument_ceremonial_rubrics(
            is_conditional=True,
            actor="Priest",
            realia="Chalice",
            hydrate_units=True,
            limit=10,
        )
        assert res["total_matches"] > 0
        assert len(res["units"]) <= 10
        first_u = res["units"][0]
        assert first_u["is_conditional"] is True
        assert "Priest" in first_u["actors_referenced"]
        assert "Chalice" in first_u["realia_referenced"]
        hydrated = [u for u in res["units"] if "atomic_unit" in u]
        if hydrated:
            assert hydrated[0]["atomic_unit"]["unit_class"] == "RUBRIC_OR_STATUTE"
        else:
            # Verify hydration works on a monument with live aligned corpus_ids (e.g. 1604 Striatyn Liturgikon)
            res_hyd = engine.resolve_monument_ceremonial_rubrics(
                monument_id="1604_striatyn_balaban_liturgikon",
                is_conditional=True,
                hydrate_units=True,
                limit=5,
            )
            assert any(
                "atomic_unit" in u and u["atomic_unit"]["unit_class"] == "RUBRIC_OR_STATUTE"
                for u in res_hyd["units"]
            )

        # 2. Query by human monument label ("2010 Lviv" and "1604 Striatyn Liturgikon")
        res_lviv = engine.resolve_monument_ceremonial_rubrics(
            monument_id="2010 Lviv",
            is_conditional=True,
            limit=5,
        )
        assert res_lviv["total_matches"] == 482
        assert all(u["monument_id"] == "2010_lviv_typikon" for u in res_lviv["units"])

        res_striatyn = engine.resolve_monument_ceremonial_rubrics(
            monument_id="1604 Striatyn Liturgikon",
            unit_subtype="SACRAMENTAL_CAUTELA",
        )
        assert res_striatyn["total_matches"] > 0
        assert all(u["monument_id"] == "1604_striatyn_balaban_liturgikon" for u in res_striatyn["units"])

        # 3. Query by short and canonical condition_category aliases
        res_cond_short = engine.resolve_monument_ceremonial_rubrics(
            is_conditional=True,
            condition_category="sunday_or_resurrection",
            limit=5,
        )
        res_cond_long = engine.resolve_monument_ceremonial_rubrics(
            is_conditional=True,
            condition_category="sunday_saturday_or_weekday_cycle",
            limit=5,
        )
        assert res_cond_short["total_matches"] == 320
        assert res_cond_long["total_matches"] == 320

        # 4. Query a registered monument outside the 10 pre-indexed target monuments via general index fallback
        res_non_target = engine.resolve_monument_ceremonial_rubrics(
            monument_id="1617_kyiv_kopystensky_horologion",
            limit=5,
        )
        assert res_non_target["total_matches"] == 1210
        assert all(u["monument_id"] == "1617_kyiv_kopystensky_horologion" for u in res_non_target["units"])

    def test_service_ceremonial_resolvers_and_state_machine_enrichment(self, engine):
        ctx = {
            "day_of_week": 0,
            "pascha_offset": 14,
            "deacon_count": 1,
            "is_hierarchical": True,
            "is_sunday_vigil": True,
            "rank": 1,
        }

        vesp = engine.resolve_vespers_ceremonial(ctx)
        assert vesp["service"] == "vespers"
        assert "monument_state_machine" in vesp
        v_sm = vesp["monument_state_machine"]
        assert v_sm["monuments_indexed_count"] == 10
        assert "Bishop" in v_sm["active_actors"]
        assert "Priest" in v_sm["active_actors"]
        assert "Deacon" in v_sm["active_actors"]
        assert "Censer" in v_sm["active_realia"]
        assert "sunday_or_resurrection" in v_sm["active_condition_categories"]
        assert "paschal_or_pentecost" in v_sm["active_condition_categories"]
        assert "hierarchical_or_clergy" in v_sm["active_condition_categories"]
        lviv_cond_counts = v_sm["by_monument"]["2010_lviv_typikon"]["active_condition_category_counts"]
        assert lviv_cond_counts["sunday_or_resurrection"] > 0
        assert lviv_cond_counts["paschal_or_pentecost"] > 0
        assert lviv_cond_counts["feast_or_rank"] > 0
        assert lviv_cond_counts["hierarchical_or_clergy"] > 0

        mat = engine.resolve_matins_ceremonial(ctx)
        assert mat["service"] == "matins"
        assert mat["monument_state_machine"]["monuments_indexed_count"] == 10
        assert "Gospel" in mat["monument_state_machine"]["active_realia"]

        lit = engine.resolve_liturgy_ceremonial(ctx)
        assert lit["service"] == "liturgy"
        assert lit["monument_state_machine"]["monuments_indexed_count"] == 10
        assert "Chalice" in lit["monument_state_machine"]["active_realia"]
        assert "Diskos" in lit["monument_state_machine"]["active_realia"]

        pres = engine.resolve_presanctified_ceremonial({"day_of_week": 3, "pascha_offset": -20, "deacon_count": 0})
        assert pres["service"] == "presanctified"
        assert "Deacon" not in pres["monument_state_machine"]["active_actors"]
        assert "lenten_or_fast" in pres["monument_state_machine"]["active_condition_categories"]
        assert pres["monument_state_machine"]["by_monument"]["2010_lviv_typikon"]["active_condition_category_counts"]["lenten_or_fast"] > 0

        hier = engine.resolve_hierarchical_ceremonial(ctx)
        assert hier["is_hierarchical"] is True
        assert "monument_state_machine" in hier
        assert hier["monument_state_machine"]["monuments_indexed_count"] == 10
