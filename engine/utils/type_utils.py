def parse_rank_integer(rank_val):
    """
    Safely parses rank representations (integers, floats, numeric strings, or taxonomic string codes)
    into standard integer ranks (1 = highest, 6 = lowest).
    
    Mapping:
    - 1: Great Feasts of Lord/Theotokos ("rank_vigil_lord", "LORD", "THEOTOKOS")
    - 2: Vigil / Polyeleos ("rank_vigil", "rank_polyeleos", "VIGIL", "POLYELEOS")
    - 3: Great Doxology ("rank_doxology", "GT_DOX")
    - 4: Six Stichera ("rank_simple_6", "SIX")
    - 5: Simple with Troparion ("SIMPLE", "ALLELUIA")
    - 6: Simple without Troparion ("rank_simple_4", "NO")
    """
    if rank_val is None:
        return 6
    if isinstance(rank_val, int):
        return rank_val
    if isinstance(rank_val, float):
        return int(rank_val)
    
    # Normalize string and convert integer strings without try/except ValueError: pass
    rank_str = str(rank_val).strip()
    unsigned = rank_str[1:] if rank_str[:1] in ("+", "-") else rank_str
    if unsigned and unsigned.isascii() and unsigned.isdigit():
        return int(rank_str)

    rank_str = rank_str.lower()
    
    if "lord" in rank_str or "theotokos" in rank_str:
        return 1
    if "vigil" in rank_str or "polyeleos" in rank_str:
        return 2
    if "doxology" in rank_str or "gt_dox" in rank_str or "dox" in rank_str:
        return 3
    if "simple_6" in rank_str or "six" in rank_str:
        return 4
    if "simple_4" in rank_str or rank_str == "no":
        return 6
    if "simple" in rank_str or "alleluia" in rank_str:
        return 5
        
    # Default fallback
    return 6
