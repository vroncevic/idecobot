# -*- coding: UTF-8 -*-

'''
Module
    core_service_coverage_test.py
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
    Unit tests covering core service, kinematics, DSL lexer, parser, linter, and compiler branches.
'''

from __future__ import annotations

from unittest import TestCase, main
from unittest.mock import MagicMock

from idecobot.core.model.communication.protocol_constants import ProtocolConstants
from idecobot.core.model.dsl.ast.mycobot_command_type import MyCobotCommandType
from idecobot.core.model.dsl.ast.mycobot_instruction import MyCobotInstruction
from idecobot.core.model.dsl.ast.mycobot_program import MyCobotProgram
from idecobot.core.model.dsl.token.dsl_grammar_constants import DslGrammarConstants
from idecobot.core.model.dsl.token.mycobot_token import MyCobotToken
from idecobot.core.model.dsl.token.mycobot_token_type import MyCobotTokenType
from idecobot.core.model.kinematics.mycobot_bounds import MyCobotBounds
from idecobot.core.service.dsl.compiler.commands.move_coords_command_compiler import (
    MoveCoordsCommandCompiler,
)
from idecobot.core.service.dsl.compiler.commands.move_joints_command_compiler import (
    MoveJointsCommandCompiler,
)
from idecobot.core.service.dsl.compiler.commands.power_command_compiler import (
    PowerCommandCompiler,
)
from idecobot.core.service.dsl.compiler.commands.relax_command_compiler import (
    RelaxCommandCompiler,
)
from idecobot.core.service.dsl.compiler.commands.speed_command_compiler import (
    SpeedCommandCompiler,
)
from idecobot.core.service.dsl.compiler.commands.tool_command_compiler import (
    ToolCommandCompiler,
)
from idecobot.core.service.dsl.compiler.commands.wait_command_compiler import (
    WaitCommandCompiler,
)
from idecobot.core.service.dsl.dsl_service_factory import DslServiceFactory
from idecobot.core.service.dsl.lexer.mycobot_lexer import MyCobotLexer
from idecobot.core.service.dsl.linter.mycobot_linter import MyCobotLinter
from idecobot.core.service.dsl.linter.rules.ground_safety_rule import GroundSafetyRule
from idecobot.core.service.dsl.linter.rules.jerk_limit_rule import JerkLimitRule
from idecobot.core.service.dsl.linter.rules.joint_bounds_rule import JointBoundsRule
from idecobot.core.service.dsl.linter.rules.speed_limit_rule import SpeedLimitRule
from idecobot.core.service.dsl.linter.rules.workspace_reach_rule import WorkspaceReachRule
from idecobot.core.service.dsl.mycobot_dsl_service import MyCobotDslService
from idecobot.core.service.dsl.parser.commands.home_command_parser import HomeCommandParser
from idecobot.core.service.dsl.parser.commands.move_command_parser import MoveCommandParser
from idecobot.core.service.dsl.parser.commands.power_command_parser import PowerCommandParser
from idecobot.core.service.dsl.parser.commands.relax_command_parser import RelaxCommandParser
from idecobot.core.service.dsl.parser.commands.speed_command_parser import SpeedCommandParser
from idecobot.core.service.dsl.parser.commands.tool_command_parser import ToolCommandParser
from idecobot.core.service.dsl.parser.commands.wait_command_parser import WaitCommandParser
from idecobot.core.service.dsl.parser.mycobot_parser import MyCobotParser
from idecobot.core.service.engine import Service
from idecobot.core.service.kinematics.kinematic_validator import KinematicValidator
from idecobot.setup.bounds_loader import BoundsLoader

__author__ = 'Vladimir Roncevic'
__copyright__ = '(C) 2027, https://vroncevic.github.io/idecobot'
__credits__ = ['Vladimir Roncevic', 'Python Software Foundation']
__license__ = 'https://github.com/vroncevic/idecobot/blob/dev/LICENSE'
__version__ = '1.0.4'
__maintainer__ = 'Vladimir Roncevic'
__email__ = 'elektron.ronca@gmail.com'
__status__ = 'Updated'


class TestCoreServiceCoverage(TestCase):
    '''
        Unit tests for core service, kinematics, and DSL pipeline coverage.

        It defines:

            :methods:
                | setUp - Initializes shared bounds, grammar, and protocol constants.
                | test_service_engine_and_kinematics_getters - Verifies Service and validator getters.
                | test_lexer_comments_mismatch_and_tokenize_line - Verifies lexer branches.
                | test_parser_and_command_parsers - Verifies parser error paths and versions.
                | test_linter_and_rules - Verifies linter and all rule diagnostics and metadata.
                | test_dsl_service_error_and_compiler_versions - Verifies DSL error handling and compiler versions.
    '''

    def setUp(self) -> None:
        '''
            Initializes domain bounds, grammar, and protocol constants.

            :exceptions: None.
        '''
        self.bounds: MyCobotBounds = BoundsLoader.load()
        self.grammar: DslGrammarConstants = DslGrammarConstants()
        self.proto: ProtocolConstants = ProtocolConstants()
        self.validator: KinematicValidator = KinematicValidator(bounds=self.bounds)
        self.dsl_service: MyCobotDslService = DslServiceFactory.create(
            bounds=self.bounds,
            validator=self.validator,
            protocol_constants=self.proto,
            grammar=self.grammar
        )

    def test_service_engine_and_kinematics_getters(self) -> None:
        '''
            Verifies Service.get_bounds, get_streamer, get_version and KinematicValidator.get_version.

            :exceptions: None.
        '''
        mock_streamer: MagicMock = MagicMock()
        mock_controller: MagicMock = MagicMock()
        service: Service = Service(
            bounds=self.bounds,
            validator=self.validator,
            dsl_service=self.dsl_service,
            streamer=mock_streamer,
            controller=mock_controller
        )
        self.assertIs(service.get_bounds(), self.bounds)
        self.assertIs(service.get_streamer(), mock_streamer)
        self.assertEqual(service.get_version(), '1.0.4')
        self.assertEqual(self.validator.get_version(), '1.0.4')

    def test_lexer_comments_mismatch_and_tokenize_line(self) -> None:
        '''
            Verifies MyCobotLexer tokenize, tokenize_line, comments, mismatch errors, and version.

            :exceptions: None.
        '''
        lexer: MyCobotLexer = MyCobotLexer(grammar=self.grammar)
        self.assertEqual(lexer.get_version(), '1.0.4')

        tokens = lexer.tokenize('# comment line\nMOVE J1:10\n')
        self.assertTrue(any(t.token_type == MyCobotTokenType.COMMENT for t in tokens))

        with self.assertRaises(ValueError):
            lexer.tokenize('MOVE @10')

        line_tokens = lexer.tokenize_line('MOVE J1:10 # trailing\n', line_number=3)
        types = [t.token_type for t in line_tokens]
        self.assertIn(MyCobotTokenType.COMMAND, types)
        self.assertIn(MyCobotTokenType.IDENTIFIER, types)
        self.assertIn(MyCobotTokenType.COLON, types)
        self.assertIn(MyCobotTokenType.NUMBER, types)
        self.assertIn(MyCobotTokenType.COMMENT, types)

        with self.assertRaises(ValueError):
            lexer.tokenize_line('MOVE $bad', line_number=2)

    def test_parser_and_command_parsers(self) -> None:
        '''
            Verifies MyCobotParser and all command parser error branches and versions.

            :exceptions: None.
        '''
        lexer: MyCobotLexer = MyCobotLexer(grammar=self.grammar)
        home_p: HomeCommandParser = HomeCommandParser()
        relax_p: RelaxCommandParser = RelaxCommandParser()
        power_p: PowerCommandParser = PowerCommandParser()
        speed_p: SpeedCommandParser = SpeedCommandParser()
        wait_p: WaitCommandParser = WaitCommandParser()
        move_p: MoveCommandParser = MoveCommandParser(grammar=self.grammar)
        tool_p: ToolCommandParser = ToolCommandParser(grammar=self.grammar)

        for cmd_parser in (home_p, relax_p, power_p, speed_p, wait_p, move_p, tool_p):
            self.assertEqual(cmd_parser.get_version(), '1.0.4')

        parser: MyCobotParser = MyCobotParser(
            parsers=(home_p, relax_p, power_p, speed_p, wait_p, move_p, tool_p)
        )
        self.assertEqual(parser.get_version(), '1.0.4')

        # Empty statement returns None
        self.assertIsNone(parser.parse_statement([], ''))

        # Non-command first token
        with self.assertRaises(ValueError):
            parser.parse_statement(
                [MyCobotToken(MyCobotTokenType.IDENTIFIER, 'FOO', 1, 1)], 'FOO'
            )

        # Unrecognized command keyword
        with self.assertRaises(ValueError):
            parser.parse_statement(
                [MyCobotToken(MyCobotTokenType.COMMAND, 'UNKNOWN', 1, 1)], 'UNKNOWN'
            )

        # POWER command
        pwr_inst = power_p.parse(
            [MyCobotToken(MyCobotTokenType.COMMAND, 'POWER', 1, 1)], 1, 'POWER'
        )
        self.assertEqual(pwr_inst.command_type, MyCobotCommandType.POWER)

        # SPEED invalid
        with self.assertRaises(ValueError):
            speed_p.parse([MyCobotToken(MyCobotTokenType.COMMAND, 'SPEED', 1, 1)], 1, 'SPEED')

        # WAIT invalid
        with self.assertRaises(ValueError):
            wait_p.parse([MyCobotToken(MyCobotTokenType.COMMAND, 'WAIT', 1, 1)], 1, 'WAIT')

        # MOVE cartesian
        cart_tokens = lexer.tokenize_line('MOVE X:100 Y:50 Z:120', 1)
        cart_inst = move_p.parse(cart_tokens, 1, 'MOVE X:100 Y:50 Z:120')
        self.assertEqual(cart_inst.command_type, MyCobotCommandType.MOVE_COORDS)

        # MOVE missing colon
        with self.assertRaises(ValueError):
            move_p.parse(lexer.tokenize_line('MOVE J1 10', 1), 1, 'MOVE J1 10')

        # MOVE non-number after colon
        with self.assertRaises(ValueError):
            move_p.parse(lexer.tokenize_line('MOVE J1:ABC', 1), 1, 'MOVE J1:ABC')

        # MOVE mixed joints and coords
        with self.assertRaises(ValueError):
            move_p.parse(lexer.tokenize_line('MOVE J1:10 X:100', 1), 1, 'MOVE J1:10 X:100')

        # MOVE with no coordinates
        with self.assertRaises(ValueError):
            move_p.parse(lexer.tokenize_line('MOVE', 1), 1, 'MOVE')

        # TOOL missing action
        with self.assertRaises(ValueError):
            tool_p.parse([MyCobotToken(MyCobotTokenType.COMMAND, 'TOOL', 1, 1)], 1, 'TOOL')

        # TOOL invalid action
        with self.assertRaises(ValueError):
            tool_p.parse(lexer.tokenize_line('TOOL INVALID', 1), 1, 'TOOL INVALID')

        # TOOL with SPEED:50 as IDENTIFIER and extra ignored token
        tool_tokens = [
            MyCobotToken(MyCobotTokenType.COMMAND, 'TOOL', 1, 1),
            MyCobotToken(MyCobotTokenType.IDENTIFIER, 'GRIP', 1, 6),
            MyCobotToken(MyCobotTokenType.IDENTIFIER, 'EXTRA', 1, 11),
            MyCobotToken(MyCobotTokenType.IDENTIFIER, 'SPEED', 1, 17),
            MyCobotToken(MyCobotTokenType.COLON, ':', 1, 22),
            MyCobotToken(MyCobotTokenType.NUMBER, '55', 1, 23),
        ]
        tool_inst = tool_p.parse(tool_tokens, 1, 'TOOL GRIP EXTRA SPEED:55')
        self.assertEqual(tool_inst.parameters['speed'], 55.0)

    def test_linter_and_rules(self) -> None:
        '''
            Verifies MyCobotLinter and all safety rules including rule_name and get_version.

            :exceptions: None.
        '''
        ground_rule: GroundSafetyRule = GroundSafetyRule(bounds=self.bounds.spatial)
        jerk_rule: JerkLimitRule = JerkLimitRule(bounds=self.bounds.trajectory)
        joint_rule: JointBoundsRule = JointBoundsRule(validator=self.validator)
        speed_rule: SpeedLimitRule = SpeedLimitRule(bounds=self.bounds.speed)
        reach_rule: WorkspaceReachRule = WorkspaceReachRule(bounds=self.bounds.spatial)

        for rule in (ground_rule, jerk_rule, joint_rule, speed_rule, reach_rule):
            self.assertTrue(len(rule.get_name()) > 0)
            self.assertEqual(rule.get_version(), '1.0.4')

        linter: MyCobotLinter = MyCobotLinter(
            rules=(ground_rule, jerk_rule, joint_rule, speed_rule, reach_rule)
        )
        self.assertEqual(linter.get_version(), '1.0.4')

        # Program with ground collision, workspace reach exceeded, jerk exceeded, and speed violations
        bad_prog: MyCobotProgram = MyCobotProgram(
            instructions=(
                MyCobotInstruction(
                    command_type=MyCobotCommandType.MOVE_COORDS,
                    line_number=1,
                    parameters={'x': 300.0, 'y': 300.0, 'z': -50.0, 'speed': 150.0},
                    raw_text='MOVE X:300 Y:300 Z:-50'
                ),
                MyCobotInstruction(
                    command_type=MyCobotCommandType.SPEED,
                    line_number=2,
                    parameters={'value': 200.0},
                    raw_text='SPEED 200'
                ),
                MyCobotInstruction(
                    command_type=MyCobotCommandType.MOVE_JOINTS,
                    line_number=3,
                    parameters={'j1': 0.0},
                    raw_text='MOVE J1:0'
                ),
                MyCobotInstruction(
                    command_type=MyCobotCommandType.MOVE_JOINTS,
                    line_number=4,
                    parameters={'j1': 120.0},
                    raw_text='MOVE J1:120'
                ),
            )
        )
        self.assertFalse(linter.is_valid(bad_prog))
        self.assertTrue(len(ground_rule.lint(bad_prog)) > 0)
        self.assertTrue(len(reach_rule.lint(bad_prog)) > 0)
        self.assertTrue(len(speed_rule.lint(bad_prog)) >= 2)
        self.assertTrue(len(jerk_rule.lint(bad_prog)) > 0)

        good_prog: MyCobotProgram = MyCobotProgram(
            instructions=(
                MyCobotInstruction(
                    command_type=MyCobotCommandType.HOME,
                    line_number=1,
                    parameters={},
                    raw_text='HOME'
                ),
            )
        )
        self.assertTrue(linter.is_valid(good_prog))

    def test_dsl_service_error_and_compiler_versions(self) -> None:
        '''
            Verifies MyCobotDslService parse error handling and command compiler versions.

            :exceptions: None.
        '''
        self.assertEqual(self.dsl_service.get_version(), '1.0.4')
        prog, diags = self.dsl_service.validate('MOVE @invalid')
        self.assertIsNone(prog)
        self.assertEqual(len(diags), 1)

        compilers = (
            MoveCoordsCommandCompiler(
                constants=self.proto,
                default_delay=self.proto.default_frame_delay
            ),
            MoveJointsCommandCompiler(
                constants=self.proto,
                default_delay=self.proto.default_frame_delay
            ),
            PowerCommandCompiler(constants=self.proto),
            RelaxCommandCompiler(constants=self.proto),
            SpeedCommandCompiler(default_speed=self.bounds.speed.default_speed),
            ToolCommandCompiler(constants=self.proto),
            WaitCommandCompiler(constants=self.proto),
        )
        for comp in compilers:
            self.assertEqual(comp.get_version(), '1.0.4')


if __name__ == '__main__':
    main()
