"""Extrae la llave mas reciente de los logs nuevos de Mi Fitness."""
import re

PAT = re.compile(r'(encryptKey|huamiAuthKey|authKey|auth_key|token)["\':= ]{1,4}([0-9a-fA-F]{32})')

ARCHIVOS = [
    r"C:\lchz\mifitness_logs\nuevo\log\XiaomiFit.main.log.bak.1",
    r"C:\lchz\mifitness_logs\nuevo\log\XiaomiFit.main.log",
]

ultimo, linea, arch = None, -1, ""
for f in ARCHIVOS:
    for n, line in enumerate(open(f, "r", errors="ignore"), 1):
        for m in PAT.finditer(line):
            ultimo, linea, arch = m.group(2), n, f.split("\\")[-1]

if ultimo is None:
    raise SystemExit("No se encontro ninguna llave en los logs")

open(r"C:\lchz\token.txt", "w").write(ultimo + "\n")
print("Guardada en token.txt:", ultimo[:4] + "..." + ultimo[-4:], "| archivo", arch, "| linea", linea)
