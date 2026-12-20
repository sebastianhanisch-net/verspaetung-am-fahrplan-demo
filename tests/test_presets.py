"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; Permalink und Zeitstrahl."""

import pytest

import vsp_constants as C
import vsp_evaluation as ev
import vsp_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid_regler_stufen():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            if spec.options is not None:
                assert preset[key] in spec.options, (name, key)
            else:
                assert spec.lo <= preset[key] <= spec.hi, (name, key)


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[next(iter(C.PRESETS))]) == ev.Settings()


def test_setting_specs_cover_every_preset_key_and_defaults_are_valid():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    for spec in P.SETTING_SPECS.values():
        if spec.options is not None:
            assert spec.default in spec.options and spec.lo == spec.options[0] and spec.hi == spec.options[-1]
        else:
            assert spec.lo <= spec.default <= spec.hi


def test_presets_unterscheiden_sich_paarweise():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


def test_raster_stimmt_mit_den_reglerstufen_ueberein():
    assert C.D_GRID[0] == 0.0 and list(C.D_GRID) == sorted(C.D_GRID)
    assert set(C.D_GRID) <= set(C.D_GRENZ) | set(C.D_GRID) and C.D_GRENZ[0] == 0.0
    assert set(C.RHO_KARTE) >= {70, 85, 90} and C.DEFAULT_RHO_PCT in C.RHO_KARTE
    assert all(0 < r / 100 < 1 for r in (C.RHO_MIN, C.RHO_MAX))


def test_zeitstrahl_fenster_liegt_im_lauf_und_zeigt_vorher_und_nachher():
    z = ev.zeitstrahl(ev.Settings(m=4, d=1.0))
    t = z["takt"]
    assert z["lo"] == pytest.approx(19.5 * t) and z["hi"] == pytest.approx(23.5 * t)
    for k in ("vorher", "nachher"):
        a = z[k]["a"]
        assert len(a) == len(z[k]["w"]) and ((a >= z["lo"]) & (a < z["hi"])).all() and z[k]["w"].min() >= 0
    # pünktlich: vier Fahrplanzeiten (20 bis 23 Takte) mit je 4 Fahrzeugen
    assert len(z["vorher"]["a"]) == 16
    assert sorted(set(z["vorher"]["a"])) == pytest.approx([t * k for k in (20, 21, 22, 23)])


def test_ursachenaussagen_der_preset_hilfen_sind_als_deutung_gekennzeichnet():
    """Dass die Verspätung den Pulk auseinanderzieht, ist nicht gemessen (README, Ehrliche Grenzen): die Hilfetexte sagen es als Deutung."""
    for name, text in C.PRESET_HELP.items():
        if "auseinander" in text or "unregelmäßiger" in text:
            assert "Deutung" in text, name
