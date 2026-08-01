import os
import tempfile
import unittest

from src import load_test


class ReportGenerationTests(unittest.TestCase):
    def test_escribir_reporte_crea_archivo_txt(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = load_test.escribir_reporte(
                ["linea1", "linea2"],
                {
                    "exitosas": 2,
                    "bloqueadas": 1,
                    "errores": 0,
                    "duracion_total": 1.23,
                    "tiempo_promedio": 0.5,
                    "rps": 2,
                },
                output_dir=tmpdir,
            )

            self.assertTrue(os.path.exists(ruta))
            with open(ruta, "r", encoding="utf-8") as archivo:
                contenido = archivo.read()

            self.assertIn("linea1", contenido)
            self.assertIn("RESULTADOS", contenido)
            self.assertIn("Exitosas", contenido)


if __name__ == "__main__":
    unittest.main()
