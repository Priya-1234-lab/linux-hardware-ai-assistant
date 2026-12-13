import unittest

from ai.agent import dispatch_tool
from tools.command_runner import ALLOWED_COMMANDS, run_allowed_command


class SafetyTests(unittest.TestCase):
    def test_unknown_command_is_rejected(self):
        with self.assertRaises(ValueError):
            run_allowed_command("arbitrary_shell")

    def test_commands_are_fixed_argument_tuples(self):
        self.assertTrue(ALLOWED_COMMANDS)
        for argv in ALLOWED_COMMANDS.values():
            self.assertIsInstance(argv, tuple)
            self.assertTrue(argv)

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(ValueError):
            dispatch_tool("run_shell_command", {})

    def test_tool_arguments_are_rejected(self):
        with self.assertRaises(ValueError):
            dispatch_tool("get_cpu_info", {"command": "whoami"})


if __name__ == "__main__":
    unittest.main()
