# -*- coding: UTF-8 -*-

'''
Module
    engine_test.py
Copyright
    Copyright (C) 2027 Vladimir Roncevic <elektron.ronca@gmail.com>
    idecobot is free software: you can redistribute it and/or modify it
    under the terms of the GNU General Public License as published by the
    Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.
    idecobot is distributed in the hope that it will be useful, but
    WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
    See the GNU General Public License for more details.
    You should have received a copy of the GNU General Public License along
    with this program. If not, see <http://www.gnu.org/licenses/>.
Info
    Unit tests for IDECobot top-level engine lifecycle and execution.
'''

from __future__ import annotations

from unittest import TestCase, main
from unittest.mock import MagicMock, patch

from ats_utilities.exceptions.ats_value_error import ATSValueError

from idecobot.engine import IDECobot
from idecobot.infrastructure.gui.engine import IDECobotGUI
from idecobot.setup.bundle import IDECobotBundle
from idecobot.setup.factory import IDECobotBundleFactory

__author__ = 'Vladimir Roncevic'
__copyright__ = '(C) 2027, https://vroncevic.github.io/idecobot'
__credits__ = ['Vladimir Roncevic', 'Python Software Foundation']
__license__ = 'https://github.com/vroncevic/idecobot/blob/dev/LICENSE'
__version__ = '1.0.4'
__maintainer__ = 'Vladimir Roncevic'
__email__ = 'elektron.ronca@gmail.com'
__status__ = 'Updated'


class TestIDECobotEngine(TestCase):
    '''
        Unit tests for IDECobot engine initialization and command processing.

        It defines:

            :methods:
                | setUp - Initializes a fresh application bundle.
                | tearDown - Destroys Tk root window if initialized.
                | test_init_and_process_success - Verifies successful init and CLI execution.
                | test_process_nonzero_returncode - Verifies False on nonzero CLI returncode.
                | test_init_validation_error - Verifies ATSValueError handling in init.
                | test_init_unexpected_error - Verifies generic Exception handling in init.
                | test_process_ats_error - Verifies ATSValueError handling in process.
                | test_process_unexpected_error - Verifies generic Exception handling in process.
    '''

    def setUp(self) -> None:
        '''
            Initializes IDECobotBundle before each test.

            :exceptions: None.
        '''
        self.bundle: IDECobotBundle = IDECobotBundleFactory.create_bundle()
        if isinstance(self.bundle.gui, IDECobotGUI):
            self.bundle.gui.get_bundle().root.withdraw()

    def tearDown(self) -> None:
        '''
            Destroys Tk root window after each test.

            :exceptions: None.
        '''
        if isinstance(self.bundle.gui, IDECobotGUI):
            self.bundle.gui.get_bundle().root.destroy()

    def test_init_and_process_success(self) -> None:
        '''
            Verifies IDECobot initializes cleanly and returns True when CLI succeeds.

            :exceptions: None.
        '''
        engine: IDECobot = IDECobot(self.bundle)
        self.assertTrue(engine.is_initialized())
        with patch.object(self.bundle.cli, 'run', return_value={'returncode': 0}):
            self.assertTrue(engine.process(verbose=True))

    def test_process_nonzero_returncode(self) -> None:
        '''
            Verifies IDECobot.process returns False when CLI returns nonzero code.

            :exceptions: None.
        '''
        engine: IDECobot = IDECobot(self.bundle)
        with patch.object(
            self.bundle.cli, 'run', return_value={'returncode': 1, 'stderr': 'err'}
        ):
            self.assertFalse(engine.process())

    def test_init_validation_error(self) -> None:
        '''
            Verifies ATSValueError during validation leaves engine uninitialized.

            :exceptions: None.
        '''
        with patch(
            'idecobot.engine.IDECobotBundleValidator.validate',
            side_effect=ATSValueError('bad bundle')
        ):
            engine: IDECobot = IDECobot(self.bundle)
        self.assertFalse(engine.is_initialized())
        self.assertFalse(engine.process())

    def test_init_unexpected_error(self) -> None:
        '''
            Verifies unexpected Exception during init is caught safely.

            :exceptions: None.
        '''
        with patch(
            'idecobot.engine.IDECobotBundleValidator.validate',
            side_effect=RuntimeError('unexpected')
        ):
            engine: IDECobot = IDECobot(self.bundle)
        self.assertFalse(engine.is_initialized())

    def test_process_ats_error(self) -> None:
        '''
            Verifies ATSValueError raised during CLI execution returns False.

            :exceptions: None.
        '''
        engine: IDECobot = IDECobot(self.bundle)
        mock_cli: MagicMock = MagicMock()
        mock_cli.run.side_effect = ATSValueError('cli error')
        with patch.object(engine, '_cli', mock_cli):
            self.assertFalse(engine.process())

    def test_process_unexpected_error(self) -> None:
        '''
            Verifies unexpected Exception raised during CLI execution returns False.

            :exceptions: None.
        '''
        engine: IDECobot = IDECobot(self.bundle)
        mock_cli: MagicMock = MagicMock()
        mock_cli.run.side_effect = RuntimeError('boom')
        with patch.object(engine, '_cli', mock_cli):
            self.assertFalse(engine.process())


if __name__ == '__main__':
    main()
