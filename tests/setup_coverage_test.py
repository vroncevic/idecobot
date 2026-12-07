# -*- coding: UTF-8 -*-

'''
Module
    setup_coverage_test.py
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
    Unit tests covering setup, CLI setup, and GUI setup edge cases and metadata.
'''

from __future__ import annotations

from os import remove
from tempfile import NamedTemporaryFile
from tkinter import TclError, Tk
from unittest import TestCase, main
from unittest.mock import MagicMock, patch

from idecobot.core.model.kinematics.mycobot_bounds import MyCobotBounds
from idecobot.infrastructure.cli.setup.bundle import CLIBundle
from idecobot.infrastructure.cli.setup.factory import CLIBundleFactory
from idecobot.infrastructure.cli.setup.options import CLIBundleOptions
from idecobot.infrastructure.cli.setup.registry import CLIBundleRegistry
from idecobot.infrastructure.gui.engine import IDECobotGUI
from idecobot.infrastructure.gui.setup.bundle import GUIBundle
from idecobot.infrastructure.gui.setup.dep_validator import GUIBundleDependenciesValidator
from idecobot.infrastructure.gui.setup.factory import GUIBundleFactory
from idecobot.infrastructure.gui.setup.gui_bundle_factory_constants import (
    GUIBundleFactoryConstants,
)
from idecobot.infrastructure.gui.setup.gui_event_handler import GUIEventHandler
from idecobot.infrastructure.gui.setup.keys import GUIBundleKeys
from idecobot.infrastructure.gui.setup.opt_validator import GUIBundleOptionsValidator
from idecobot.infrastructure.gui.setup.options import GUIBundleOptions
from idecobot.infrastructure.gui.setup.registry import GUIBundleRegistry
from idecobot.infrastructure.gui.setup.validator import GUIBundleValidator
from idecobot.infrastructure.gui.toolbar.toolbar import Toolbar
from idecobot.setup.bounds_loader import BoundsLoader
from idecobot.setup.bundle import IDECobotBundle
from idecobot.setup.factory import IDECobotBundleFactory
from idecobot.setup.keys import IDECobotBundleKeys
from idecobot.setup.options import IDECobotBundleOptions
from idecobot.setup.registry import IDECobotBundleRegistry

__author__ = 'Vladimir Roncevic'
__copyright__ = '(C) 2027, https://vroncevic.github.io/idecobot'
__credits__ = ['Vladimir Roncevic', 'Python Software Foundation']
__license__ = 'https://github.com/vroncevic/idecobot/blob/dev/LICENSE'
__version__ = '1.0.4'
__maintainer__ = 'Vladimir Roncevic'
__email__ = 'elektron.ronca@gmail.com'
__status__ = 'Updated'


class TestSetupCoverage(TestCase):
    '''
        Unit tests for setup, CLI setup, and GUI setup modules.

        It defines:

            :methods:
                | test_bounds_loader_malformed_json - Tests malformed JSON fallback.
                | test_root_factory_with_options_and_versions - Tests factory options and versions.
                | test_gui_validators_is_valid - Tests is_valid True and False branches.
                | test_gui_factory_tcl_error_and_toolbar_callbacks - Tests TclError fallback and callbacks.
    '''

    def test_bounds_loader_malformed_json(self) -> None:
        '''
            Verifies BoundsLoader falls back to defaults on invalid JSON.

            :exceptions: None.
        '''
        with NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as tmp:
            tmp.write('{invalid json')
            tmp_path: str = tmp.name

        try:
            options: IDECobotBundleOptions = {
                IDECobotBundleKeys.OPTION_ROBOT_CONFIG: tmp_path
            }
            bounds: MyCobotBounds = BoundsLoader.load(options=options)
            self.assertEqual(bounds.speed.default_speed, 30)
        finally:
            remove(tmp_path)

    def test_root_factory_with_options_and_versions(self) -> None:
        '''
            Verifies IDECobotBundleFactory with explicit options and version getters.

            :exceptions: None.
        '''
        options: IDECobotBundleOptions = {
            IDECobotBundleKeys.OPTION_ROBOT_CONFIG: BoundsLoader.get_default_config_path()
        }
        bundle: IDECobotBundle = IDECobotBundleFactory.create_bundle(options=options)
        try:
            self.assertEqual(IDECobotBundleFactory.get_version(), '1.0.4')
            self.assertEqual(IDECobotBundleRegistry.get_version(), '1.0.4')
            self.assertEqual(CLIBundleFactory.get_version(), '1.0.4')
            self.assertEqual(CLIBundleRegistry.get_version(), '1.0.4')
            self.assertEqual(GUIBundleFactory.get_version(), '1.0.4')
            self.assertEqual(GUIBundleRegistry.get_version(), '1.0.4')

            cli_bundle: CLIBundle = CLIBundleFactory.create_bundle(
                options=CLIBundleOptions(
                    service=bundle.service,
                    parser=bundle.base.option_manager,
                    gui=bundle.gui
                )
            )
            cli_dict: dict[str, object] = cli_bundle.to_dict()
            self.assertIn('service', cli_dict)
            if isinstance(bundle.gui, IDECobotGUI):
                gui_dict: dict[str, object] = bundle.gui.get_bundle().to_dict()
                self.assertIn('root', gui_dict)
        finally:
            if isinstance(bundle.gui, IDECobotGUI):
                bundle.gui.get_bundle().root.destroy()

    def test_gui_validators_is_valid(self) -> None:
        '''
            Verifies is_valid methods on GUI bundle, options, and dependencies validators.

            :exceptions: None.
        '''
        bundle: IDECobotBundle = IDECobotBundleFactory.create_bundle()
        try:
            if isinstance(bundle.gui, IDECobotGUI):
                gui_bundle: GUIBundle = bundle.gui.get_bundle()
                self.assertTrue(GUIBundleValidator.is_valid(gui_bundle))
                self.assertFalse(GUIBundleValidator.is_valid(None))  # type: ignore[arg-type]

                valid_opts: GUIBundleOptions = {
                    GUIBundleKeys.OPTION_SERVICE: gui_bundle.service,
                    GUIBundleKeys.OPTION_SCANNER: gui_bundle.scanner,
                    GUIBundleKeys.OPTION_STORAGE: gui_bundle.storage
                }
                self.assertTrue(GUIBundleOptionsValidator.is_valid(valid_opts))
                self.assertFalse(GUIBundleOptionsValidator.is_valid({}))

                valid_deps: dict[str, object] = {
                    GUIBundleKeys.DEPENDENCY_SERVICE: gui_bundle.service,
                    GUIBundleKeys.DEPENDENCY_SCANNER: gui_bundle.scanner,
                    GUIBundleKeys.DEPENDENCY_STORAGE: gui_bundle.storage,
                    GUIBundleKeys.DEPENDENCY_ROOT: gui_bundle.root,
                    GUIBundleKeys.DEPENDENCY_MENU_BAR: gui_bundle.menu_bar,
                    GUIBundleKeys.DEPENDENCY_TOOLBAR: gui_bundle.toolbar,
                    GUIBundleKeys.DEPENDENCY_PORT_PANEL: gui_bundle.port_panel,
                    GUIBundleKeys.DEPENDENCY_JOG_PANEL: gui_bundle.jog_panel,
                    GUIBundleKeys.DEPENDENCY_EDITOR_PANEL: gui_bundle.editor_panel,
                    GUIBundleKeys.DEPENDENCY_LOG_PANEL: gui_bundle.log_panel,
                    GUIBundleKeys.DEPENDENCY_STATUS_BAR: gui_bundle.status_bar
                }
                self.assertTrue(GUIBundleDependenciesValidator.is_valid(valid_deps))  # type: ignore[arg-type]
                self.assertFalse(GUIBundleDependenciesValidator.is_valid({}))  # type: ignore[arg-type]
        finally:
            if isinstance(bundle.gui, IDECobotGUI):
                bundle.gui.get_bundle().root.destroy()

    def test_gui_factory_tcl_error_and_toolbar_callbacks(self) -> None:
        '''
            Verifies GUIBundleFactory handles TclError on maximize and wires home/relax callbacks.

            :exceptions: None.
        '''
        bundle: IDECobotBundle = IDECobotBundleFactory.create_bundle()
        try:
            if isinstance(bundle.gui, IDECobotGUI):
                gui_bundle: GUIBundle = bundle.gui.get_bundle()
                opts: GUIBundleOptions = {
                    GUIBundleKeys.OPTION_SERVICE: gui_bundle.service,
                    GUIBundleKeys.OPTION_SCANNER: gui_bundle.scanner,
                    GUIBundleKeys.OPTION_STORAGE: gui_bundle.storage
                }
                root: Tk = Tk()
                root.withdraw()
                try:
                    with patch.object(root, 'attributes', side_effect=TclError('no zoomed')):
                        with patch.object(root, 'state', side_effect=TclError('no state')):
                            created: GUIBundle = GUIBundleFactory.create_bundle(
                                options=opts,
                                handler=GUIEventHandler(),
                                root=root,
                                constants=GUIBundleFactoryConstants()
                            )
                    if isinstance(created.toolbar, Toolbar):
                        created.toolbar.set_connected(True)
                        with patch.object(
                            gui_bundle.service.get_controller(), 'home', MagicMock()
                        ) as mock_home:
                            with patch.object(
                                gui_bundle.service.get_controller(), 'power', MagicMock()
                            ) as mock_power:
                                created.toolbar._btn_home.invoke()
                                created.toolbar._btn_relax.invoke()
                                mock_home.assert_called_once()
                                mock_power.assert_called_once_with(False)
                finally:
                    root.destroy()
        finally:
            if isinstance(bundle.gui, IDECobotGUI):
                bundle.gui.get_bundle().root.destroy()


if __name__ == '__main__':
    main()
