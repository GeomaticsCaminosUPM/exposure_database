import json

import geopandas as gpd
import pandas as pd
import pytest
import shapely

import exposure_database as ed
from exposure_database import modules
from exposure_database import structural_systems as ss


def _fp(**cols):
    n = len(next(iter(cols.values())))
    return gpd.GeoDataFrame(
        {"id": [f"a{i}" for i in range(n)], **cols},
        geometry=[shapely.box(i * 0.001, 0, i * 0.001 + 0.0005, 0.0005) for i in range(n)],
        crs=4326,
    )


def test_normalise_codes_and_aliases():
    assert ss.normalise(" cr ") == "CR"
    assert ss.normalise("Reinforced Concrete") == "CR"
    assert ss.normalise("URM") == "MUR"
    assert ss.normalise("M") == "M"
    assert ss.validate("m").expands_to == ("MCF", "MR")
    assert "CR_LWAL" in ss.codes()


@pytest.mark.parametrize("bad", ["xyz", None, float("nan"), "", "  "])
def test_normalise_invalid(bad):
    with pytest.raises(ValueError):
        ss.normalise(bad)


def test_normalise_series_reports_bad_and_keeps_empty():
    codes, bad = ss.normalise_series(pd.Series(["cr", "foo", None, "foo", "", "wood"]))
    assert codes.tolist() == ["CR", None, None, None, None, "W"]
    assert bad == ["foo"]


def test_priority_and_source():
    fp = _fp(
        cadaster_structuralSystem=["CR", "S", None, None],
        survey_structuralSystem=["MUR", None, None, None],
    )
    out = modules.run_structural_system(fp, predictor=lambda g: ["W"] * 3 + ["ADO"])
    assert out["structuralSystemDetail"].tolist() == ["MUR", "S", "W", "ADO"]
    assert out["structuralSystemSource"].tolist() == ["user_survey", "cadaster", "ml", "ml"]
    assert out["ml_structuralSystem"].tolist() == ["W", "W", "W", "ADO"]


def test_no_model_leaves_none():
    out = modules.run_structural_system(_fp(survey_structuralSystem=["S", None]))
    assert out["structuralSystemSource"].tolist() == ["user_survey", "none"]
    assert pd.isna(out["structuralSystemDetail"].iloc[1])
    assert "ml_structuralSystem" not in out


def test_invalid_warns_once_and_is_missing():
    fp = _fp(survey_structuralSystem=["CR", "bricks", "bricks", "tent"])
    with pytest.warns(UserWarning, match="3 values") as rec:
        out = modules.run_structural_system(fp)
    msg = str(rec[0].message)
    assert len(rec) == 1 and "survey_structuralSystem" in msg and "'bricks' (2)" in msg and "'tent' (1)" in msg
    assert "fall back" in msg and "cadaster" in msg
    assert out["structuralSystemDetail"].iloc[0] == "CR"
    assert out["structuralSystemDetail"].iloc[1:].isna().all()


def test_custom_priority_and_predictions_series_by_id():
    fp = _fp(cadaster_structuralSystem=["CR", "CR"], survey_structuralSystem=["MUR", "MUR"])
    pred = pd.Series(["W", "S"], index=["a1", "a0"])
    out = modules.run_structural_system(
        fp, ["ml_structuralSystem", "cadaster_structuralSystem"], ml_predictions=pred
    )
    assert out["structuralSystemDetail"].tolist() == ["S", "W"]
    assert out["structuralSystemSource"].tolist() == ["ml", "ml"]


def test_build_integration(tmp_path, monkeypatch):
    fp = _fp(cadaster_structuralSystem=["CR", None, None], survey_structuralSystem=[None, "urm", None])
    current = {"fp": fp}
    monkeypatch.setattr(ed.api, "get_footprints", lambda *a, **k: current["fp"])
    kw = {
        "height": False,
        "roof": False,
        "year": False,
        "attributes": False,
        "out": None,
        "cache_dir": tmp_path,
    }
    gdf = ed.build(footprints=fp, structural_system_ml=lambda g: ["M"] * len(g), **kw)
    assert gdf["structuralSystemDetail"].tolist() == ["CR", "MUR", "M"]
    assert gdf["structuralSystemSource"].tolist() == ["cadaster", "user_survey", "ml"]
    assert "cadaster_structuralSystem" in gdf
    # no columns and no model: the step does not run
    current["fp"] = _fp(x=[1, 2])
    plain = ed.build(footprints=_fp(x=[1, 2]), **kw)
    assert "structuralSystemDetail" not in plain


def _proba():
    return pd.DataFrame(
        {"CR": [0.2, 0.0, 0.0], "mcf": [0.6, 3.0, 0.0], "wood": [0.2, 1.0, 0.0], "zzz": [1, 1, 1]}
    )


def test_distribution_known_is_one_and_ml_is_normalised():
    fp = _fp(survey_structuralSystem=["MUR", None, None], cadaster_structuralSystem=[None, None, None])
    with pytest.warns(UserWarning, match="zzz"):
        out = modules.run_structural_system(fp, ml_probabilities=_proba())
    d = out["structuralSystemDistribution"]
    assert d.iloc[0] == {"MUR": 1.0}
    assert d.iloc[1] == pytest.approx({"MCF": 0.75, "W": 0.25})
    assert sum(d.iloc[1].values()) == pytest.approx(1.0)
    assert d.iloc[2] is None
    assert out["ml_structuralSystem"].iloc[:2].tolist() == ["MCF", "MCF"]
    assert out["structuralSystemDetail"].iloc[:2].tolist() == ["MUR", "MCF"] and pd.isna(
        out["structuralSystemDetail"].iloc[2]
    )
    assert out["structuralSystemSource"].tolist() == ["user_survey", "ml", "none"]


def test_distribution_invalid_known_falls_to_ml_and_empty_without_ml():
    fp = _fp(survey_structuralSystem=["bricks", None])
    out = modules.run_structural_system(fp, ml_probabilities=pd.DataFrame({"CR": [1, 0], "S": [0, 0]}))
    assert out["structuralSystemDistribution"].iloc[0] == {"CR": 1.0}
    assert out["structuralSystemDistribution"].iloc[1] is None
    plain = modules.run_structural_system(_fp(survey_structuralSystem=["S", None]))
    assert plain["structuralSystemDistribution"].iloc[0] == {"S": 1.0}
    assert plain["structuralSystemDistribution"].iloc[1] is None


def test_ml_class_without_probabilities_has_no_distribution():
    out = modules.run_structural_system(_fp(survey_structuralSystem=[None]), ml_predictions=pd.Series(["CR"]))
    assert out["structuralSystemDetail"].tolist() == ["CR"]
    assert out["structuralSystemDistribution"].iloc[0] is None


def test_predictor_returning_probabilities_and_columns():
    fp = _fp(x=[1, 2])
    out = modules.run_structural_system(
        fp, predictor=lambda g: pd.DataFrame({"CR": [1.0, 0.5], "W": [0.0, 0.5]})
    )
    assert out["structuralSystemDetail"].tolist() == ["CR", "CR"]
    assert out["structuralSystemDistribution"].iloc[1] == {"CR": 0.5, "W": 0.5}
    wide = _fp(ml_structuralSystemProbabilities_CR=[0.5, 0.0], ml_structuralSystemProbabilities_MR=[0.5, 1.0])
    out = modules.run_structural_system(wide)
    assert out["structuralSystemDistribution"].iloc[1] == {"MR": 1.0}
    asdict = _fp(ml_structuralSystemProbabilities=['{"CR": 2, "W": 2}', None])
    out = modules.run_structural_system(asdict)
    assert out["structuralSystemDistribution"].iloc[0] == {"CR": 0.5, "W": 0.5}
    assert out["structuralSystemDistribution"].iloc[1] is None


def test_frame_and_json_round_trip():
    dist = pd.Series([{"CR": 0.7, "MUR": 0.3}, None, {"W": 1.0}], index=["a", "b", "c"])
    wide = ss.distribution_to_frame(dist)
    assert wide.loc["a", "CR"] == 0.7 and wide.loc["a", "S_LFM"] == 0.0 and wide.loc["b"].isna().all()
    back = ss.frame_to_distribution(wide.fillna(0.0))
    assert back["a"] == pytest.approx({"CR": 0.7, "MUR": 0.3}) and back["b"] is None
    text = ss.distribution_to_json(dist)
    assert text["a"] == '{"CR": 0.7, "MUR": 0.3}' and text["b"] is None
    assert [ss.distribution_from_json(v) for v in text] == dist.tolist()


def test_build_saves_json(tmp_path, monkeypatch):
    fp = _fp(survey_structuralSystem=["CR", None])
    monkeypatch.setattr(ed.api, "get_footprints", lambda *a, **k: fp)
    kw = {"height": False, "roof": False, "year": False, "attributes": False, "cache_dir": tmp_path}
    gdf = ed.build(
        footprints=fp,
        structural_system_ml=pd.DataFrame({"W": [1.0, 0.4], "S": [0.0, 0.6]}),
        out=tmp_path / "o.gpkg",
        **kw,
    )
    assert gdf["structuralSystemDistribution"].iloc[1] == pytest.approx({"W": 0.4, "S": 0.6})
    back = gpd.read_file(tmp_path / "o.gpkg")
    assert back["structuralSystemDistribution"].iloc[0] == '{"CR": 1.0}'
    assert ss.decode_from_storage(back)["structuralSystemDistribution"].iloc[1] == pytest.approx(
        {"S": 0.6, "W": 0.4}
    )
    ed.save(gdf, tmp_path / "o.parquet")
    pq = gpd.read_parquet(tmp_path / "o.parquet")
    assert isinstance(pq["structuralSystemDistribution"].iloc[0], str)


def test_list_size_and_groups():
    assert len(ss.codes()) == 15
    for code in ("CR", "S_LFM", "W", "MUR", "MCF", "MR", "ADO", "M"):
        assert code in ss.codes()
    assert ss.groups() == ("RC", "S", "W", "MUR", "MRC", "E", "I")
    assert ss.codes() == ("CR", "CR_LWAL", "CR_LDUAL", "CR_LFINF", "S_LFM", "S_LFBR", "SRC", "W", "MUR", "MCF", "MR", "M", "ADO", "EU", "I")
    assert all(s.group in ss.GROUP_BY_CODE for s in ss.SYSTEMS)
    members = [c for g in ss.groups() for c in ss.members(g)]
    assert sorted(members) == sorted(ss.codes())


def test_masonry_groups_stay_apart():
    assert ss.group_of("MUR") == ss.group_of("MUR_ST") == "MUR" and ss.normalise("MUR_ST") == "MUR"
    assert ss.group_of("MR") == ss.group_of("MCF") == ss.group_of("M") == "MRC"
    assert ss.members("MUR") == ("MUR",)


@pytest.mark.parametrize(
    "gem, code",
    [("WHE", "W"), ("wwd", "W"), ("WBB", "W"), ("W_OTH", "W"), ("W_HE", "W"), ("CR_LFLS", "CR"), ("PC", "CR"), ("S_SL", "S_LFM"), ("S_PF", "S_LFM"), ("ETC", "EU"), ("ER", "EU"), ("ET99", "EU"), ("rammed earth", "EU"), ("WLI", "W"), ("ME", "S_LFM"), ("SO", "S_LFM"),
     ("SL", "S_LFM"), ("M99", "M"), ("ETR", "EU"), ("CR/LFLSINF", "CR"), ("SRC", "SRC"),
     ("STRUB", "MUR"), ("MUR_ST", "MUR"), ("S_SR_LFBR", "S_LFBR"), ("S_SR_LFM", "S_LFM"), ("W_LPB", "W"), ("portal frame", "S_LFM")],
)  # fmt: skip
def test_gem_codes_and_old_codes_normalise(gem, code):
    assert ss.normalise(gem) == code


def test_unknown_material_and_unlisted_codes_are_invalid():
    for bad in ("MAT99", "L99", "unknown", "LH", "HYB", "CU", "MO"):
        with pytest.raises(ValueError):
            ss.normalise(bad)


def test_aggregate_distribution():
    d = {"MR": 0.2, "MCF": 0.2, "MUR": 0.3, "cr": 0.3}
    assert ss.aggregate_distribution(d) == pytest.approx({"MRC": 0.4, "MUR": 0.3, "RC": 0.3})
    assert ss.aggregate_distribution('{"WHE": 1}', "code") == {"W": 1.0}
    assert ss.aggregate_distribution(None) is None
    assert ss.classes_to_groups() == {"ADO": "E", "CR": "RC", "MR": "MRC", "S": "S"}
    with pytest.raises(ValueError):
        ss.aggregate_distribution(d, "x")


def test_two_levels():
    assert ss.to_group("urm") == "MUR"
    assert ss.to_group("mrc") == "MRC"
    assert {g: ss.default_member(g) for g in ss.groups()} == {
        "RC": "CR", "S": "S_LFM", "W": "W", "MUR": "MUR", "MRC": "MR", "E": "ADO", "I": "I"
    }  # fmt: skip
    assert ss.expand_group("MRC") == ("MR", "MCF", "M")
    assert all(ss.default_member(g) in ss.members(g) for g in ss.groups())
    assert ss.normalise("MRC", allow_group=True) == "MRC"
    with pytest.raises(ValueError):
        ss.normalise("MRC")
    assert ss.aggregate_distribution({"MRC": 0.5, "MUR": 0.5}) == {"MRC": 0.5, "MUR": 0.5}


def test_step_accepts_groups_and_adds_group_column():
    fp = _fp(survey_structuralSystem=["MRC", "cr", None])
    out = modules.run_structural_system(fp)
    assert out["structuralSystemDetail"].tolist()[:2] == ["MRC", "CR"]
    assert out["structuralSystem"].tolist()[:2] == ["MRC", "RC"]
    assert out["structuralSystemDistribution"].iloc[0] == {"MRC": 1.0}


def test_m_warns_and_maps_to_mrc():
    fp = _fp(survey_structuralSystem=["M", "MUR"])
    with pytest.warns(UserWarning, match="Avoid it"):
        out = modules.run_structural_system(fp)
    assert out["structuralSystem"].tolist() == ["MRC", "MUR"]


def test_group_codes_do_not_clash_with_specific_meaning():
    assert not set(ss.groups()) & (set(ss.codes()) - {"W", "MUR", "I"})
    for g in ("W", "MUR"):
        assert ss.default_member(g) == g


@pytest.mark.parametrize("text", ["S/W", "W/S", " w / s ", "s/W", "SL/W", "sl/w"])
def test_combined_canonical_order_spaces_case(text):
    assert ss.normalise(text) == "S/W"
    assert ss.is_combined(text)


@pytest.mark.parametrize("bad", ["S/S", "s / S", "S/xyz", "M/S", "/S", "S/", "S/W/S"])
def test_combined_invalid(bad):
    with pytest.raises(ValueError):
        ss.normalise(bad)
    assert not ss.is_combined(bad)


def test_combined_weights_and_validate():
    assert ss.expand_combined("W/S") == {"S_LFM": 0.5, "W": 0.5}
    assert ss.expand_combined("S/W", {"w/s": 0.8}) == pytest.approx({"S_LFM": 0.8, "W": 0.2})
    assert ss.expand_combined("CR") == {"CR": 1.0}
    with pytest.raises(ValueError):
        ss.expand_combined("S/W", {"S/W": 1.5})
    with pytest.raises(ValueError):
        ss.validate("S/W")


def test_combined_groups_and_distribution_split():
    assert ss.to_group("W/S") == "S/W"
    assert ss.group_of("S/W") == "S/W"
    assert ss.to_group("S_LFM/S_LFBR") == "S"
    d = {"S/W": 0.6, "CR": 0.4}
    assert ss.aggregate_distribution(d) == pytest.approx({"S": 0.3, "W": 0.3, "RC": 0.4})
    assert ss.aggregate_distribution(d, "code", {"S/W": 0.75}) == pytest.approx(
        {"S_LFM": 0.45, "W": 0.15, "CR": 0.4}
    )
    wide = pd.DataFrame({"S/W": [0.6], "CR": [0.4]})
    clean, bad = ss.clean_probabilities(wide)
    assert not bad and clean.iloc[0].to_dict() == pytest.approx({"S/W": 0.6, "CR": 0.4})
    clean, bad = ss.clean_probabilities(wide, expand_combined=True)
    assert not bad and clean.iloc[0].to_dict() == pytest.approx({"S_LFM": 0.3, "W": 0.3, "CR": 0.4})


def test_step_with_combined_system():
    out = modules.run_structural_system(_fp(survey_structuralSystem=["w/s", "CR"]))
    assert out["structuralSystemDetail"].tolist() == ["S/W", "CR"]
    assert out["structuralSystem"].tolist() == ["S/W", "RC"]
    assert out["structuralSystemDistribution"].iloc[0] == {"S/W": 1.0}
    assert json.loads(out["structuralSystemMemberWeights"].iloc[0]) == {"S/W": {"S_LFM": 0.5, "W": 0.5}}
    assert out["structuralSystemMemberWeights"].iloc[1] is None
    ex = modules.run_structural_system(_fp(survey_structuralSystem=["w/s", "CR"]), expand_combined=True)
    assert ex["structuralSystemDistribution"].iloc[0] == {"S_LFM": 0.5, "W": 0.5}


def test_plain_steel_is_the_group_s():
    assert ss.group_of("S") == "S" and ss.group_of("steel") == "S"
    assert ss.normalise("S", allow_group=True) == ss.normalise("steel", allow_group=True) == "S"
    with pytest.raises(ValueError):
        ss.normalise("S")
    assert ss.normalise("S_PF") == ss.normalise("S_SL") == ss.normalise("SL") == "S_LFM"
    assert "S" not in ss.BY_CODE and "S_PF" not in ss.BY_CODE
    assert ss.members("S") == ("S_LFM", "S_LFBR", "SRC") and ss.default_member("S") == "S_LFM"
    out = modules.run_structural_system(_fp(survey_structuralSystem=["S", "CR"]))
    assert out["structuralSystemDetail"].tolist() == ["S", "CR"]
    assert out["structuralSystem"].tolist() == ["S", "RC"]


def test_joined_classes_keep_their_names():
    assert ss.normalise("E/I/MUR") == ss.normalise("mur/e/i") == "MUR/E/I"
    assert ss.expand_combined("MUR/E/I") == pytest.approx({"MUR": 0.25, "ADO": 0.25, "EU": 0.25, "I": 0.25})
    assert ss.expand_combined("S/W", {"S/W": {"S": 0.1, "S_LFBR": 0.1, "W": 0.8}}) == pytest.approx(
        {"S_LFM": 0.1, "S_LFBR": 0.1, "W": 0.8}
    )
    keys = {k for d in modules.run_structural_system(
        _fp(survey_structuralSystem=["S/W", "MUR/E/I"]))["structuralSystemDistribution"] for k in d}
    assert keys == {"S/W", "MUR/E/I"}


def test_group_forms_are_parsed():
    assert ss.normalise("RC/W", allow_group=True) == "RC/W"
    assert ss.normalise("S/W", allow_group=True) == "S/W"
    assert ss.normalise("S", allow_group=True) == "S"
    assert ss.normalise("S/W") == "S/W"
    assert ss.normalise("SL/W") == "S/W"
    assert ss.to_group("S/W") == "S/W"
    assert ss.group_of("S/W") == "S/W"
    assert ss.expand_combined("S/W", {"S/W": 0.7}) == pytest.approx({"S_LFM": 0.7, "W": 0.3})
    with pytest.raises(ValueError):
        ss.normalise("SF/W")


def test_gem_strings_follow_v2_syntax():
    import re

    pattern = re.compile(r"^[A-Z0-9]+(\+[A-Z0-9]+)*(/L[A-Z0-9]+)?$")
    assert len(ss.SYSTEMS) == 15
    for s in (x for x in ss.SYSTEMS if x.code != "I"):
        assert pattern.match(s.gem_taxonomy), s
        assert ss.normalise(s.gem_taxonomy) == s.code
    assert ss.BY_CODE["CR"].gem_taxonomy == "CR+CIP/LFM"
    assert ss.BY_CODE["S_LFM"].gem_taxonomy == "S+SR/LFM"
    assert ss.BY_CODE["W"].gem_taxonomy == "W+WLI/LWAL"
    assert ss.normalise("CR/LFM") == "CR"
    assert ss.normalise("w+ws/lwal") == "W"


def test_unknown_values_fall_back_to_next_source_and_cap_list():
    junk = [f"junk{i}" for i in range(15)]
    fp = _fp(survey_structuralSystem=junk + ["CR"], cadaster_structuralSystem=["MUR"] * 16)
    with pytest.warns(UserWarning, match="survey_structuralSystem") as rec:
        out = modules.run_structural_system(fp)
    assert "and 5 more" in str(rec[0].message)
    assert out["structuralSystemDetail"].tolist() == ["MUR"] * 15 + ["CR"]
    assert out["structuralSystemSource"].iloc[0] == "cadaster"


def test_two_output_columns_detail_and_group():
    out = modules.run_structural_system(_fp(survey_structuralSystem=["MCF", "CR", "MRC"]))
    assert out["structuralSystemDetail"].tolist() == ["MCF", "CR", "MRC"]
    assert out["structuralSystem"].tolist() == ["MRC", "RC", "MRC"]
    assert "structuralSystemGroup" not in out


def test_input_structural_system_with_specific_codes_warns_and_is_ignored():
    fp = _fp(structuralSystem=["CR", "MRC"], survey_structuralSystem=[None, None])
    with pytest.warns(UserWarning, match="not group codes"):
        out = modules.run_structural_system(fp)
    assert out["structuralSystemSource"].tolist() == ["none", "none"]
    assert out["structuralSystemDetail"].isna().all()


def test_informal_class_basics():
    assert ss.normalise(" i ") == "I"
    assert ss.group_of("I") == "I"
    assert ss.to_group("I") == "I"
    assert ss.members("I") == ("I",)
    assert ss.default_member("I") == "I"
    assert ss.BY_CODE["I"].gem_taxonomy is None
    assert len(ss.SYSTEMS) == 15 and len(ss.GROUPS) == 7
    assert ss.aggregate_distribution({"I": 0.4, "CR": 0.6}) == {"I": 0.4, "RC": 0.6}


@pytest.mark.parametrize("bad", ["I/I", "i / I"])
def test_informal_never_combines(bad):
    with pytest.raises(ValueError):
        ss.normalise(bad)
    with pytest.raises(ValueError):
        ss.normalise(bad, allow_group=True)


def test_run_structural_system_informal(recwarn):
    fp = _fp(survey_structuralSystem=["I", None, "I/I"], cadaster_structuralSystem=["CR", "i", "CR"])
    out = modules.run_structural_system(fp)
    assert list(out["structuralSystemDetail"]) == ["I", "I", "CR"]
    assert list(out["structuralSystem"]) == ["I", "I", "RC"]
    assert out["structuralSystemDistribution"].iloc[0] == {"I": 1.0}
    assert out["structuralSystemDistribution"].iloc[1] == {"I": 1.0}
    texts = [str(w.message) for w in recwarn.list if "structuralSystem" in str(w.message)]
    assert any("'I/I'" in t for t in texts)
    assert not any("'I'" in t or "'i'" in t for t in texts)


def test_label_map():
    s = pd.Series(["M", " m ", "CR", None])
    out = ss.apply_label_map(s, {"M": "mrc"})
    assert list(out)[:3] == ["MRC", "MRC", "CR"] and pd.isna(out.iloc[3])
    with pytest.raises(ValueError):
        ss.apply_label_map(s, {"M": "nope"})
    fp = _fp(survey_structuralSystem=["M", "CR"])
    with pytest.warns(UserWarning, match="structuralSystemDetail M"):
        plain = modules.run_structural_system(fp, label_map=None)
    assert plain["structuralSystemDetail"].iloc[0] == "M"
    import warnings

    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        mapped = modules.run_structural_system(fp, label_map={"M": "MRC"})
    assert mapped["structuralSystemDetail"].iloc[0] == "MRC"
    assert not rec


def _three_city_fake(fp):
    """Mimics model.predict(fp, expand=True): MUR/E/I expanded, S/W kept as a class."""
    return pd.DataFrame({
        "ml_structuralSystem": ["MUR/E/I", "S/W"],
        "ml_structuralSystemModel": ["full", "no_roof"],
        "RC": [0.1, 0.1], "MRC": [0.2, 0.1], "S/W": [0.0, 0.6], "MUR/E/I": [0.7, 0.2],
        "ml_structuralSystemMemberWeights": [
            {"S/W": {"S_LFM": 0.25, "W": 0.75}, "MUR/E/I": {"MUR": 0.1, "ADO": 0.6, "EU": 0.1, "I": 0.2}},
            {"S/W": {"S_LFM": 0.25, "W": 0.75}, "MUR/E/I": {"MUR": 0.1, "ADO": 0.6, "EU": 0.1, "I": 0.2}},
        ],
    })


def test_three_city_classes_stay_valid_and_sum_to_one(recwarn):
    out = modules.run_structural_system(_fp(x=[0, 1]), predictor=_three_city_fake)
    assert not [w for w in recwarn if "not valid structural systems" in str(w.message)]
    assert out["structuralSystemDetail"].tolist() == ["MUR/E/I", "S/W"]
    assert out["structuralSystem"].tolist() == ["MUR/E/I", "S/W"]
    assert out["ml_structuralSystemModel"].tolist() == ["full", "no_roof"]
    for d in out["structuralSystemDistribution"]:
        assert set(d) <= {"RC", "S/W", "MRC", "MUR/E/I"} and sum(d.values()) == pytest.approx(1.0)
    w = json.loads(out["structuralSystemMemberWeights"].iloc[1])
    assert w["S/W"] == {"S_LFM": 0.25, "W": 0.75}


def test_expand_combined_uses_member_weights():
    out = modules.run_structural_system(_fp(x=[0, 1]), predictor=_three_city_fake, expand_combined=True)
    d = out["structuralSystemDistribution"].iloc[1]
    assert set(d) == {"RC", "MRC", "S_LFM", "W", "MUR", "ADO", "EU", "I"}
    assert d["S_LFM"] == pytest.approx(0.6 * 0.25) and d["W"] == pytest.approx(0.6 * 0.75)
    assert d["ADO"] == pytest.approx(0.2 * 0.6) and sum(d.values()) == pytest.approx(1.0)


def test_equal_split_without_weights():
    out = modules.run_structural_system(_fp(x=[0]), ml_probabilities=pd.DataFrame({"MUR/E/I": [1.0]}), expand_combined=True)
    assert out["structuralSystemDistribution"].iloc[0] == pytest.approx({"MUR": 0.25, "ADO": 0.25, "EU": 0.25, "I": 0.25})


def test_member_shares_override_default_weights():
    w = {"S/W": {"S": 0.02, "W": 0.06}}
    assert ss.expand_combined("S/W", w) == pytest.approx({"S_LFM": 0.25, "W": 0.75})
    with pytest.raises(ValueError):
        ss.expand_combined("S/W", {"S/W": {"CR": 1.0}})


def test_ml_predictor_calls_expand():
    seen = {}

    class M:
        def predict(self, fp, **kw):
            seen.update(kw)
            return _three_city_fake(fp)

        def member_weights(self, fp, priors=None):
            return [{}, {}]

    ss.ml_predictor(M(), variant="no_roof")(_fp(x=[0, 1]))
    assert seen == {"variant": "no_roof"}


def test_ml_prior_columns_pass_through_without_warning(recwarn):
    def fake(fp):
        t = _three_city_fake(fp)
        t["ml_structuralSystemPrior"] = ["area", "region:north"]
        t["ml_structuralSystemEntropy"] = [1.2, 0.8]
        t["ml_structuralSystemMargin"] = [0.1, 0.3]
        return t

    out = modules.run_structural_system(_fp(x=[0, 1]), predictor=fake)
    assert not [w for w in recwarn if "not valid structural systems" in str(w.message)]
    assert out["ml_structuralSystemPrior"].tolist() == ["area", "region:north"]
    assert out["ml_structuralSystemMargin"].tolist() == [0.1, 0.3]
    assert sum(out["structuralSystemDistribution"].iloc[0].values()) == pytest.approx(1.0)


def test_combined_class_column_is_valid_and_kept(recwarn):
    out = modules.run_structural_system(_fp(x=[0, 1]), ml_probabilities=pd.DataFrame({"MUR/E/I": [1.0, 1.0]}))
    assert not [w for w in recwarn if "not valid" in str(w.message)]
    assert out["structuralSystemDistribution"].iloc[0] == {"MUR/E/I": 1.0}
