import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules.setdefault('Domoticz', types.ModuleType('Domoticz'))

import domoticz_runtime
import domoticz_devices
import easee_helpers
import equalizer_logic


class _Plugin:
    pass


class TextBucketTest(unittest.TestCase):
    def test_watts_ignore_small_flicker(self):
        self.assertEqual(easee_helpers.text_watts(714), 700)
        self.assertEqual(easee_helpers.text_watts(730), 750)
        self.assertEqual(easee_helpers.text_watts(24), 0)
        self.assertEqual(easee_helpers.text_watts(-80), -100)

    def test_phase_text_uses_coarse_steps(self):
        plugin = _Plugin()
        volts = equalizer_logic._format_phase_triple(plugin, [226.4, 227.2, 224.1], 'V')
        amps = equalizer_logic._format_phase_triple(plugin, [0.2, 4.2, 4.3], 'A')
        self.assertEqual(volts, '226 / 228 / 224')
        self.assertEqual(amps, '0.0 / 4.0 / 4.5')


class TextNvalueTest(unittest.TestCase):
    def test_overview_update_does_not_flip_nvalue(self):
        class Dev:
            def __init__(self):
                self.calls = []

            def Update(self, **kwargs):
                self.calls.append(kwargs)

        dev = Dev()
        domoticz_runtime.Devices = {7: dev}
        original = domoticz_devices.resolve_core_unit
        domoticz_devices.resolve_core_unit = lambda *args, **kwargs: 7
        try:
            plugin = _Plugin()
            domoticz_devices.update_core_text(plugin, 'Dag overzicht', 'zelfde tekst')
            domoticz_devices.update_core_text(plugin, 'Dag overzicht', 'zelfde tekst')
        finally:
            domoticz_devices.resolve_core_unit = original
        self.assertEqual([call['nValue'] for call in dev.calls], [0, 0])
        self.assertEqual(dev.calls[0]['sValue'], 'zelfde tekst')


if __name__ == '__main__':
    unittest.main()
