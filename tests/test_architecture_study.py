import sys,tempfile
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from architecture_study import inspect_geometry
class ArchitectureAnalysisTests(unittest.TestCase):
    def test_rejects_wrong_cell_count(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"g.vtp"
            p.write_text('<VTKFile><PolyData><Piece><Points><DataArray>0 0 0</DataArray></Points></Piece></PolyData></VTKFile>')
            with self.assertRaises(ValueError):inspect_geometry(p)
if __name__=="__main__":unittest.main()
