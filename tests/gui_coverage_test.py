# -*- coding: UTF-8 -*-

'''
Module
    gui_coverage_test.py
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
    Comprehensive unit tests covering GUI engine, stream, log, menu, editor, jog, and theme.
'''

from __future__ import annotations

from os.path import join
from tempfile import TemporaryDirectory
from tkinter import Frame
from unittest import TestCase, main
from unittest.mock import MagicMock, patch

from idecobot.core.model.communication.mycobot_frame import MyCobotFrame
from idecobot.core.model.communication.stream_progress import StreamProgress
from idecobot.core.model.communication.stream_state import StreamState
from idecobot.infrastructure.gui.editor.editor_constants import EditorConstants
from idecobot.infrastructure.gui.editor.editor_panel_factory import EditorPanelFactory
from idecobot.infrastructure.gui.engine import IDECobotGUI
from idecobot.infrastructure.gui.jog.jog_constants import JogConstants
from idecobot.infrastructure.gui.jog.jog_coordinator import JogCoordinator
from idecobot.infrastructure.gui.log.log_panel_factory import LogPanelFactory
from idecobot.infrastructure.gui.menu.menu_bar import MenuBar
from idecobot.infrastructure.gui.menu.menu_bar_factory import MenuBarFactory
from idecobot.infrastructure.gui.setup.bundle import GUIBundle
from idecobot.infrastructure.gui.theme.color_palette import ColorPalette
from idecobot.infrastructure.gui.theme.font_config import FontConfig
from idecobot.infrastructure.gui.theme.theme import ThemeManager
from idecobot.infrastructure.storage.workspace_constants import WorkspaceConstants
from idecobot.infrastructure.storage.workspace_service import WorkspaceService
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


class TestGuiCoverage(TestCase):
    '''
        Unit tests covering GUI engine, panels, handlers, and factories.

        It defines:

            :methods:
                | setUp - Initializes IDECobotBundle and withdraws root window.
                | tearDown - Destroys root window if still alive.
                | test_gui_engine_lifecycle_and_streaming - Tests start, stop, load, connect, stream, progress.
                | test_status_bar_and_connection_panel - Tests StatusBar and ConnectionPanel edges.
                | test_log_panel_console_and_bytecode - Tests LogPanel, SerialConsole, BytecodePreview.
                | test_menu_bar_and_handlers_and_theme - Tests MenuBar, FileMenuHandler, HelpMenuHandler, Theme.
                | test_editor_panel_coordinator_and_factory - Tests CodeEditor, EditorCoordinator, factory fallback.
                | test_jog_panel_coordinator_and_factory - Tests JogPanel, subpanels, coordinator failures, callbacks.
    '''

    def setUp(self) -> None:
        '''
            Initializes IDECobotBundle before each test.

            :exceptions: None.
        '''
        self.bundle: IDECobotBundle = IDECobotBundleFactory.create_bundle()
        self.gui: IDECobotGUI = self.bundle.gui  # type: ignore[assignment]
        self.gui_bundle: GUIBundle = self.gui.get_bundle()
        self.gui_bundle.root.withdraw()
        self._destroyed: bool = False

    def tearDown(self) -> None:
        '''
            Destroys Tk root window if not already destroyed.

            :exceptions: None.
        '''
        if not self._destroyed:
            self.gui_bundle.root.destroy()

    def test_gui_engine_lifecycle_and_streaming(self) -> None:
        '''
            Verifies IDECobotGUI start, load_file, connect_port, run/pause/stop_stream, on_stream_progress, stop.

            :exceptions: None.
        '''
        with patch.object(self.gui_bundle.root, 'mainloop', MagicMock()) as mock_loop:
            self.gui.start()
            mock_loop.assert_called_once()

        # load_file success and failure
        with TemporaryDirectory() as tmpdir:
            script_path: str = join(tmpdir, 'demo.cobot')
            with open(script_path, 'w', encoding='utf-8') as handle:
                handle.write('HOME\n')
            self.gui.load_file(script_path)
            self.gui.load_file(join(tmpdir, 'missing.cobot'))

        # connect_port success (with immediate after callback) and failure
        controller = self.bundle.service.get_controller()
        with patch.object(controller, 'connect', return_value=True):
            with patch.object(
                self.gui_bundle.root,
                'after',
                side_effect=lambda _ms, cb: cb()
            ):
                self.assertTrue(self.gui.connect_port('MOCK', 115200))

        with patch.object(controller, 'connect', return_value=False):
            self.assertFalse(self.gui.connect_port('BAD', 115200))

        # run_stream when compile_code returns None
        with patch.object(self.gui_bundle.editor_panel, 'compile_code', return_value=None):
            self.gui.run_stream()

        # run_stream when streamer.stream returns True and False
        sample_frames: list[MyCobotFrame] = [MyCobotFrame(0x20, b'\x01', 0.05)]
        streamer = self.bundle.service.get_streamer()
        with patch.object(self.gui_bundle.editor_panel, 'compile_code', return_value=sample_frames):
            with patch.object(streamer, 'stream', return_value=True):
                self.gui.run_stream()
            with patch.object(streamer, 'stream', return_value=False):
                self.gui.run_stream()

        self.gui.pause_stream()
        self.gui.stop_stream()

        # on_stream_progress for every StreamState
        with patch.object(
            self.gui_bundle.root,
            'after_idle',
            side_effect=lambda cb: cb()
        ):
            for state in (
                StreamState.STREAMING,
                StreamState.PAUSED,
                StreamState.STOPPED,
                StreamState.ERROR,
                StreamState.CONNECTED,
            ):
                progress: StreamProgress = StreamProgress(
                    state=state,
                    current_step=1,
                    total_steps=2,
                    progress_percent=50.0,
                    command_name='MOVE'
                )
                self.gui.on_stream_progress(progress)

        # stop() destroys root
        self.gui.stop()
        self._destroyed = True

    def test_status_bar_and_connection_panel(self) -> None:
        '''
            Verifies StatusBar helpers and ConnectionPanel invalid baudrate fallback.

            :exceptions: None.
        '''
        status_bar = self.gui_bundle.status_bar
        status_bar.set_message('Ready to roll')
        status_bar.reset()
        self.assertIsNotNone(status_bar.constants)

        conn_panel = self.gui_bundle.port_panel
        conn_panel._baud_var.set('not_a_number')
        self.assertEqual(
            conn_panel.get_selected_baudrate(),
            int(conn_panel.constants.default_baudrate)
        )

    def test_log_panel_console_and_bytecode(self) -> None:
        '''
            Verifies LogPanel, SerialConsole tags/clear/properties, BytecodePreview, and LogPanelFactory.

            :exceptions: None.
        '''
        log_panel = self.gui_bundle.log_panel
        self.assertIsNotNone(log_panel.get_frame())
        self.assertIsNotNone(log_panel.console)
        self.assertIsNotNone(log_panel.bytecode)
        self.assertIsNotNone(log_panel.notebook)
        self.assertIsNotNone(log_panel.constants)
        self.assertEqual(LogPanelFactory.get_version(), '1.0.4')

        console = log_panel.console
        self.assertIsNotNone(console.get_frame())
        self.assertIsNotNone(console.constants)
        console.append_log('TX: FE FE 02 20 FA')
        console.append_log('RX: FE FE 02 20 FA')
        console.append_log('ERROR occurred')
        console.append_log('WARN threshold reached')
        console.append_log('Plain info line')

        bytecode = log_panel.bytecode
        self.assertIsNotNone(bytecode.get_frame())
        self.assertEqual(bytecode.get_version(), '1.0.4')
        self.assertIsNotNone(bytecode.constants)
        bytecode.set_frames([MyCobotFrame(0x22, b'\x00\x01', 0.1)])

        log_panel.clear()

    def test_menu_bar_and_handlers_and_theme(self) -> None:
        '''
            Verifies MenuBar delegation/properties, FileMenuHandler, HelpMenuHandler, and ThemeManager.

            :exceptions: None.
        '''
        self.assertEqual(MenuBarFactory.get_version(), '1.0.4')
        self.assertEqual(ThemeManager.get_version(), '1.0.4')

        menu_bar = self.gui_bundle.menu_bar
        if isinstance(menu_bar, MenuBar):
            self.assertIsNotNone(menu_bar.file_handler)
            self.assertIsNotNone(menu_bar.diagnostics_handler)
            self.assertIsNotNone(menu_bar.help_handler)

            with TemporaryDirectory() as tmpdir:
                valid_path: str = join(tmpdir, 'test.cobot')
                with open(valid_path, 'w', encoding='utf-8') as handle:
                    handle.write('HOME\n')

                # Open valid file
                with patch(
                    'idecobot.infrastructure.gui.menu.file_menu_handler.askopenfilename',
                    return_value=valid_path
                ):
                    menu_bar.open_script_dialog()

                # Open invalid file -> triggers OSError/ValueError showinfo
                with patch(
                    'idecobot.infrastructure.gui.menu.file_menu_handler.askopenfilename',
                    return_value=join(tmpdir, 'missing.mcbt')
                ):
                    with patch(
                        'idecobot.infrastructure.gui.menu.file_menu_handler.showinfo'
                    ) as mock_err:
                        menu_bar.open_script_dialog()
                        mock_err.assert_called_once()

                # Save file
                save_path: str = join(tmpdir, 'saved.cobot')
                with patch(
                    'idecobot.infrastructure.gui.menu.file_menu_handler.asksaveasfilename',
                    return_value=save_path
                ):
                    menu_bar.save_script_dialog()

            # Help dialogs
            with patch('idecobot.infrastructure.gui.menu.help_menu_handler.showinfo') as mock_info:
                menu_bar.show_about_dialog()
                menu_bar.show_dsl_help()
                self.assertEqual(mock_info.call_count, 2)

    def test_editor_panel_coordinator_and_factory(self) -> None:
        '''
            Verifies CodeEditor, EditorPanel, EditorCoordinator fallback, and EditorPanelFactory elif branch.

            :exceptions: None.
        '''
        editor_panel = self.gui_bundle.editor_panel
        self.assertIsNotNone(editor_panel.lbl_diagnostics)
        self.assertIsNotNone(editor_panel.editor.get_frame())
        self.assertEqual(editor_panel.editor.get_version(), '1.0.4')
        editor_panel.editor.on_scroll(0.0, 1.0)

        # Force validate_code to return program=None with empty diagnostics (hits line 148)
        with patch.object(
            self.bundle.service.get_dsl_service(),
            'validate',
            return_value=(None, ())
        ):
            ok, msg, diags = editor_panel.coordinator.validate_code('HOME')
            self.assertFalse(ok)
            self.assertEqual(msg, editor_panel.coordinator.constants.msg_validation_failed)
            self.assertEqual(diags, ())

        # EditorPanelFactory elif templates branch (default_example not in templates)
        ws_service: WorkspaceService = WorkspaceService(constants=WorkspaceConstants())
        ws_service.ensure_workspace()
        holder: Frame = Frame(self.gui_bundle.root)
        custom_consts: EditorConstants = EditorConstants(default_example='__NONEXISTENT_TEMPLATE__')
        alt_panel = EditorPanelFactory.create_editor_panel(
            parent=holder,
            dsl_service=self.bundle.service.get_dsl_service(),
            workspace_service=ws_service,
            storage=self.gui_bundle.storage,
            on_bytecode=lambda _frames: None,
            on_log=lambda _msg: None,
            palette=ColorPalette(),
            fonts=FontConfig(),
            constants=custom_consts
        )
        self.assertIsNotNone(alt_panel)

    def test_jog_panel_coordinator_and_factory(self) -> None:
        '''
            Verifies JogPanel, subpanels, JogCoordinator error paths, and JogPanelFactory handlers.

            :exceptions: None.
        '''
        jog_panel = self.gui_bundle.jog_panel
        jog_panel.reset_positions()

        self.assertIsNotNone(jog_panel.joint_panel.get_frame())
        self.assertIsNotNone(jog_panel.joint_panel.constants)
        self.assertEqual(jog_panel.joint_panel.get_version(), '1.0.4')

        self.assertIsNotNone(jog_panel.cart_panel.get_frame())
        self.assertIsNotNone(jog_panel.cart_panel.constants)
        self.assertEqual(jog_panel.cart_panel.get_version(), '1.0.4')

        self.assertIsNotNone(jog_panel.step_panel.get_frame())
        self.assertIsNotNone(jog_panel.step_panel.constants)
        self.assertIsNotNone(jog_panel.tool_panel.constants)

        # StepPanel valid and invalid step/speed values
        jog_panel.step_panel._cb_step.set('5.0')
        self.assertEqual(jog_panel.step_panel.get_step(), 5.0)
        jog_panel.step_panel._cb_step.set('bad_step')
        self.assertEqual(
            jog_panel.step_panel.get_step(),
            jog_panel.step_panel.constants.default_step
        )
        jog_panel.step_panel._cb_speed.set('bad_speed')
        self.assertEqual(
            jog_panel.step_panel.get_speed(),
            jog_panel.step_panel.constants.default_speed
        )
        jog_panel.step_panel._cb_step.set('5.0')
        jog_panel.step_panel._cb_speed.set('30%')

        # Invoke joint and cartesian jog buttons via JogPanelFactory callbacks
        with patch.object(self.bundle.service.get_controller(), 'send_angles', return_value=True):
            with patch.object(self.bundle.service.get_controller(), 'send_coords', return_value=True):
                jog_panel.joint_panel._on_jog(1, 1.0)
                jog_panel.cart_panel._on_jog('X', 1.0)

        # JogCoordinator failure branches + Z floor safety + get_version
        logs: list[str] = []
        mock_ctrl: MagicMock = MagicMock()
        mock_ctrl.send_angles.return_value = False
        mock_ctrl.send_coords.return_value = False
        mock_ctrl.set_gripper.return_value = False
        mock_ctrl.power.return_value = False
        mock_ctrl.home.return_value = False

        coord: JogCoordinator = JogCoordinator(
            controller=mock_ctrl,
            validator=self.bundle.service.get_validator(),
            constants=JogConstants(),
            on_log=logs.append
        )
        self.assertEqual(coord.get_version(), '1.0.4')
        self.assertFalse(coord.jog_joint(1, 1.0, 5.0, 30))
        coord._current_coords = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        self.assertFalse(coord.jog_cartesian('Z', -1.0, 50.0, 30))
        self.assertFalse(coord.jog_cartesian('X', 1.0, 5.0, 30))
        self.assertFalse(coord.actuate_gripper(1, 30))
        self.assertFalse(coord.toggle_power(True))
        self.assertFalse(coord.home(30))
        self.assertTrue(len(logs) >= 6)


if __name__ == '__main__':
    main()
