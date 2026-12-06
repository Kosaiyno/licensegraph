import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "contract.py"


class ContractSourceTests(unittest.TestCase):
    def load_contract_source(self) -> str:
        return SOURCE.read_text(encoding="utf-8")

    def test_contract_source_is_complete_python(self):
        source = self.load_contract_source()
        ast.parse(source)

        self.assertIn("class LicenseGraph(gl.Contract):", source)
        self.assertTrue(
            source.rstrip().endswith(
                '        return json.dumps(result, sort_keys=True)'
            )
        )

    def test_public_methods_match_deployed_contract(self):
        source = self.load_contract_source()
        expected = {
            "get_package",
            "get_project_state",
            "add_dependency",
            "add_package",
            "evaluate_package",
            "remove_dependency",
            "remove_package",
            "update_license",
            "update_policy",
        }

        methods = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name != "__init__":
                    methods.add(node.name)

        self.assertTrue(expected <= methods)

    def test_contract_preserves_consensus_and_stale_logic(self):
        source = self.load_contract_source()

        self.assertIn("gl.eq_principle.prompt_comparative", source)
        self.assertIn("gl.nondet.web.get(license_url)", source)
        self.assertIn("MAX_LICENSE_LENGTH = 20000", source)
        self.assertIn("_mark_dependents_stale", source)
        self.assertIn('decision = "REVIEW"', source)
        self.assertIn('decision = "INCOMPATIBLE"', source)
        self.assertIn('self.revisions[package_id] = (', source)


if __name__ == "__main__":
    unittest.main()
