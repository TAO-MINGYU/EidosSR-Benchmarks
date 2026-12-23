from pathlib import Path
import subprocess
import unittest


class StudyPlanTests(unittest.TestCase):
    def test_filtered_plan(self):
        script = Path(__file__).resolve().parents[1] / "study.sh"
        selection = ["--tasks", "324", "--seeds", "860"]
        for args in (["--plan", *selection], [*selection, "--plan"]):
            with self.subTest(args=args):
                output = subprocess.check_output(["bash", str(script), *args], text=True)
                counts = [int(line.split()[0]) for line in output.splitlines()[1::2]]
                self.assertEqual(counts, [3, 3, 3, 3, 1, 1, 1])
