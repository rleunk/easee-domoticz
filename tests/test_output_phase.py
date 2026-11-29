import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules.setdefault('Domoticz', types.ModuleType('Domoticz'))

import domoticz_runtime
import charger_logic


class _Plugin:
    pass


def _label(code, lang='nl'):
    domoticz_runtime.Parameters['Mode30'] = lang
    return charger_logic.output_phase_label(_Plugin(), code)


class OutputPhaseLabelTest(unittest.TestCase):
    def test_single_phase_tn(self):
        self.assertEqual(_label(10), '1-fase L1')
        self.assertEqual(_label(12), '1-fase L2')
        self.assertEqual(_label(14), '1-fase L3')

    def test_single_phase_it(self):
        self.assertEqual(_label(11), '1-fase L1-L2')
        self.assertEqual(_label(13), '1-fase L1-L3')
        self.assertEqual(_label(15), '1-fase L2-L3')

    def test_multi_phase(self):
        self.assertEqual(_label(20), '2-fasen L1+L2')
        self.assertEqual(_label(21), '2-fasen L2+L3')
        self.assertEqual(_label(22), '2-fasen L1-L2 + L2-L3')
        self.assertEqual(_label(30), '3-fasen')

    def test_english(self):
        self.assertEqual(_label(12, 'en'), '1-phase L2')
        self.assertEqual(_label(30, 'english'), '3-phase')

    def test_unassigned_and_unknown(self):
        self.assertEqual(_label(0), '')
        self.assertEqual(_label(None), '')
        self.assertEqual(_label(99), 'Fase 99')
        self.assertEqual(_label(99, 'en'), 'Phase 99')


class ChargerStatusPhaseTest(unittest.TestCase):
    def setUp(self):
        domoticz_runtime.Parameters['Mode30'] = 'nl'

    def _text(self, power_w, phase_label, session_active=True):
        return charger_logic.build_charger_status_text(
            _Plugin(), True, session_active, power_w, 'Laden', '00:12', '',
            phase_label=phase_label,
        )

    def test_shows_phase_while_charging(self):
        text = self._text(3700, '1-fase L2')
        self.assertIn('⚡ Laden 00:12 · 1-fase L2', text)

    def test_hides_phase_when_idle(self):
        text = self._text(0, '1-fase L2', session_active=False)
        self.assertNotIn('1-fase L2', text)
        self.assertNotIn('⚡', text)

    def test_hides_phase_below_power_threshold(self):
        text = self._text(40, '1-fase L1')
        self.assertNotIn('1-fase L1', text)


if __name__ == '__main__':
    unittest.main()
