"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def pulk2():
    """Pulk 2 alle 4 Zeiteinheiten (8 Fahrzeuge, Fahrplanzeiten 4, 4, 8, 8, 12, 12, 16, 16); Bedienzeit 1, ein Bediener.
    Handrechnung: Das zweite Fahrzeug jedes Pulks wird um d verspätet. d = 0: Wartezeiten 0 und 1, Mittel 0,5; d = 0,5: 0 und 0,5, Mittel 0,25; 1 <= d <= 3: Mittel 0. Ab d > 3 läuft das verspätete Fahrzeug in den nächsten Pulk (d = 3,5: Mittel 0,1875)."""
    plan = np.repeat([4.0, 8.0, 12.0, 16.0], 2)
    return plan, np.ones(8)


@pytest.fixture
def einzel2():
    """Einzelfahrplan alle 2 Zeiteinheiten (8 Fahrzeuge, 2, 4, ..., 16); Bedienzeit 1, ein Bediener. Ein Fahrzeug (das erste) um 1,5 verspätet."""
    return np.arange(1, 9) * 2.0, np.ones(8)
