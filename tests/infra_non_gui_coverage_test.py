# -*- coding: UTF-8 -*-

'''
Module
    infra_non_gui_coverage_test.py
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
    Unit tests covering communication, diagnostics, and storage infrastructure branches.
'''

from __future__ import annotations

from os.path import join
from tarfile import TarError
from tempfile import TemporaryDirectory
from time import sleep
from unittest import TestCase, main
from unittest.mock import MagicMock, patch

from idecobot.core.model.communication.mycobot_frame import MyCobotFrame
from idecobot.core.model.communication.protocol_constants import ProtocolConstants
from idecobot.core.model.communication.stream_state import StreamState
from idecobot.infrastructure.communication.protocol.motion_codec import MotionCodec
from idecobot.infrastructure.communication.protocol.protocol_codec_factory import (
    ProtocolCodecFactory,
)
from idecobot.infrastructure.communication.protocol.protocol_framer import ProtocolFramer
from idecobot.infrastructure.communication.serial_port_scanner import SerialPortScanner
from idecobot.infrastructure.communication.streamer.mycobot_streamer import MyCobotStreamer
from idecobot.infrastructure.communication.streamer.robot_telemetry import RobotTelemetry
from idecobot.infrastructure.communication.transport.mock_serial_transport import (
    MockSerialTransport,
)
from idecobot.infrastructure.communication.transport.transport_constants import (
    TransportConstants,
)
from idecobot.infrastructure.diagnostics.diagnostics_constants import DiagnosticsConstants
from idecobot.infrastructure.diagnostics.joint_diagnostics_reader import (
    JointDiagnosticsReader,
)
from idecobot.infrastructure.diagnostics.servo_diagnostics_reader import (
    ServoDiagnosticsReader,
)
from idecobot.infrastructure.diagnostics.spatial_diagnostics_reader import (
    SpatialDiagnosticsReader,
)
from idecobot.infrastructure.storage.script_storage_service import ScriptStorageService
from idecobot.infrastructure.storage.storage_constants import StorageConstants
from idecobot.infrastructure.storage.workspace_constants import WorkspaceConstants
from idecobot.infrastructure.storage.workspace_service import WorkspaceService

__author__ = 'Vladimir Roncevic'
__copyright__ = '(C) 2027, https://vroncevic.github.io/idecobot'
__credits__ = ['Vladimir Roncevic', 'Python Software Foundation']
__license__ = 'https://github.com/vroncevic/idecobot/blob/dev/LICENSE'
__version__ = '1.0.4'
__maintainer__ = 'Vladimir Roncevic'
__email__ = 'elektron.ronca@gmail.com'
__status__ = 'Updated'


class TestInfraNonGuiCoverage(TestCase):
    '''
        Unit tests for non-GUI infrastructure coverage gaps.

        It defines:

            :methods:
                | test_motion_codec_and_framer_edges - Tests padding, short unpack, bad footer.
                | test_serial_port_scanner - Tests port availability check and version.
                | test_mock_serial_transport_closed - Tests closed write/read and version.
                | test_robot_telemetry_failures - Tests write failure and invalid frame decode.
                | test_streamer_edge_branches - Tests closed, already streaming, stop mid-stream, progress.
                | test_diagnostics_readers_failures - Tests missing/invalid responses across readers.
                | test_script_storage_service_edges - Tests constants, invalid ext, append ext, OSError, version.
                | test_workspace_service_edges - Tests missing dir, pre-3.12 extract, TarError, ensure_workspace.
    '''

    def test_motion_codec_and_framer_edges(self) -> None:
        '''
            Verifies MotionCodec padding/short unpack and ProtocolFramer bad footer handling.

            :exceptions: None.
        '''
        proto: ProtocolConstants = ProtocolConstants()
        codec: MotionCodec = MotionCodec(constants=proto)
        angles_frame: MyCobotFrame = codec.pack_angles([10.0], speed=30)
        self.assertEqual(len(angles_frame.payload), 13)
        coords_frame: MyCobotFrame = codec.pack_coords([100.0], speed=30)
        self.assertEqual(len(coords_frame.payload), 14)
        self.assertIsNone(codec.unpack_angles(b'\x00\x01'))
        self.assertIsNone(codec.unpack_coords(b'\x00\x01'))

        framer: ProtocolFramer = ProtocolFramer(constants=proto)
        self.assertIsNone(framer.extract_response_payload(b'\x00\x00', 5, 4, 1))

    def test_serial_port_scanner(self) -> None:
        '''
            Verifies SerialPortScanner.is_port_available and get_version.

            :exceptions: None.
        '''
        scanner: SerialPortScanner = SerialPortScanner()
        self.assertEqual(scanner.get_version(), '1.0.4')
        self.assertFalse(scanner.is_port_available('__NONEXISTENT_PORT__'))

    def test_mock_serial_transport_closed(self) -> None:
        '''
            Verifies MockSerialTransport behavior when closed and get_version.

            :exceptions: None.
        '''
        proto: ProtocolConstants = ProtocolConstants()
        transport: MockSerialTransport = MockSerialTransport(
            transport_constants=TransportConstants(),
            protocol_constants=proto
        )
        self.assertEqual(transport.write(b'\xfe\xfe'), 0)
        self.assertEqual(transport.read(8), b'')
        self.assertEqual(transport.get_version(), '1.0.4')

    def test_robot_telemetry_failures(self) -> None:
        '''
            Verifies RobotTelemetry returns None on write failure or invalid response frame.

            :exceptions: None.
        '''
        proto: ProtocolConstants = ProtocolConstants()
        codec = ProtocolCodecFactory.create(constants=proto)
        mock_transport: MagicMock = MagicMock()
        mock_transport.write.return_value = 0
        telemetry: RobotTelemetry = RobotTelemetry(
            transport=mock_transport, codec=codec, constants=proto
        )
        self.assertIsNone(telemetry.read_angles())

        mock_transport.write.side_effect = len
        mock_transport.read.return_value = b'\x00\x00'
        self.assertIsNone(telemetry.read_angles())

    def test_streamer_edge_branches(self) -> None:
        '''
            Verifies MyCobotStreamer handles closed transport, duplicate start, stop, and progress.

            :exceptions: None.
        '''
        proto: ProtocolConstants = ProtocolConstants()
        framer: ProtocolFramer = ProtocolFramer(constants=proto)
        transport: MockSerialTransport = MockSerialTransport(
            transport_constants=TransportConstants(),
            protocol_constants=proto
        )
        streamer: MyCobotStreamer = MyCobotStreamer(transport=transport, framer=framer)
        frame: MyCobotFrame = MyCobotFrame(cmd_id=0x20, payload=b'', delay_after_sec=0.05)

        # Closed transport returns False
        self.assertFalse(streamer.stream([frame]))

        transport.configure('MOCK', 115200)
        transport.open()
        # Empty frames returns False
        self.assertFalse(streamer.stream([]))

        # Stream multiple frames, check duplicate stream returns False, then stop mid-stream
        frames: list[MyCobotFrame] = [frame, frame, frame, frame]
        self.assertTrue(streamer.stream(frames))
        self.assertFalse(streamer.stream(frames))
        progress = streamer.get_progress()
        self.assertEqual(progress.total_steps, 4)
        streamer.stop()
        sleep(0.15)
        self.assertNotEqual(streamer.get_state(), StreamState.STREAMING)
        transport.close()

    def test_diagnostics_readers_failures(self) -> None:
        '''
            Verifies all diagnostics readers return error messages on missing or invalid responses.

            :exceptions: None.
        '''
        proto: ProtocolConstants = ProtocolConstants()
        codec = ProtocolCodecFactory.create(constants=proto)
        diag_const: DiagnosticsConstants = DiagnosticsConstants()
        mock_transport: MagicMock = MagicMock()
        mock_transport.is_open.return_value = True
        mock_transport.read.return_value = b''

        joint_reader: JointDiagnosticsReader = JointDiagnosticsReader(
            transport=mock_transport, codec=codec, proto=proto, constants=diag_const
        )
        self.assertIn('Failed to read joint angles', joint_reader.read_angles())
        self.assertIn('Failed to read servo temperatures', joint_reader.read_temperatures())

        # Valid response frame but unpack returns None
        valid_frame: bytes = bytes([0xFE, 0xFE, 0x0E, proto.cmd_get_angles]) + bytes(12) + bytes([0xFA])
        mock_transport.read.return_value = valid_frame
        with patch.object(codec, 'unpack_angles', return_value=None):
            self.assertIn('Invalid joint angle payload', joint_reader.read_angles())

        servo_reader: ServoDiagnosticsReader = ServoDiagnosticsReader(
            transport=mock_transport, codec=codec, proto=proto, constants=diag_const
        )
        mock_transport.read.return_value = b''
        self.assertIn('Failed to read servo voltages', servo_reader.read_voltages())

        spatial_reader: SpatialDiagnosticsReader = SpatialDiagnosticsReader(
            transport=mock_transport, codec=codec, proto=proto, constants=diag_const
        )
        self.assertIn('Failed to read Cartesian coordinates', spatial_reader.read_coords())
        self.assertEqual(spatial_reader.probe_link(), diag_const.msg_link_offline)

        mock_transport.read.return_value = valid_frame
        with patch.object(codec, 'unpack_coords', return_value=None):
            self.assertIn('Invalid Cartesian coordinate payload', spatial_reader.read_coords())

    def test_script_storage_service_edges(self) -> None:
        '''
            Verifies ScriptStorageService constants, extension handling, OSError, and version.

            :exceptions: None.
        '''
        constants: StorageConstants = StorageConstants()
        storage: ScriptStorageService = ScriptStorageService(constants=constants)
        self.assertIs(storage.constants, constants)
        self.assertEqual(storage.get_version(), '1.0.4')

        with TemporaryDirectory() as tmpdir:
            bad_ext: str = join(tmpdir, 'invalid_file.txt')
            with open(bad_ext, 'w', encoding='utf-8') as handle:
                handle.write('HOME\n')
            with self.assertRaises(ValueError):
                storage.load_script(bad_ext)

            base_path: str = join(tmpdir, 'my_script')
            self.assertTrue(storage.save_script(base_path, 'HOME\n'))

            with patch('builtins.open', side_effect=OSError('disk full')):
                self.assertFalse(storage.save_script(base_path, 'HOME\n'))

    def test_workspace_service_edges(self) -> None:
        '''
            Verifies WorkspaceService missing dir, legacy extract branch, TarError, and ensure_workspace.

            :exceptions: None.
        '''
        with TemporaryDirectory() as tmpdir:
            ws_dir: str = join(tmpdir, 'nonexistent_ws')
            ws_const: WorkspaceConstants = WorkspaceConstants(workspace_dir=ws_dir)
            ws_service: WorkspaceService = WorkspaceService(constants=ws_const)

            self.assertEqual(ws_service.list_scripts(), [])

            # ensure_workspace creates missing directory
            ensured: str = ws_service.ensure_workspace()
            self.assertEqual(ensured, ws_dir)

            # Force extract with version_info < (3, 12)
            with patch(
                'idecobot.infrastructure.storage.workspace_service.version_info', (3, 11)
            ):
                self.assertTrue(ws_service.extract_examples(force=True))

            # TarError returns False
            with patch(
                'idecobot.infrastructure.storage.workspace_service.tar_open',
                side_effect=TarError('corrupt archive')
            ):
                self.assertFalse(ws_service.extract_examples(force=True))


if __name__ == '__main__':
    main()
