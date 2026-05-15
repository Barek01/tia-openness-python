"""
tia_openness.py — Module Python pour TIA Portal Openness V19
Wrapper haut niveau autour de Siemens.Engineering API
Usage : from tia_openness import TiaSession
"""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

# ── Chemins TIA Portal V19 ───────────────────────────────────────────────────
_TIA_BIN_API    = r"C:\Program Files\Siemens\Automation\Portal V19\Bin\PublicAPI"
_TIA_PUBLIC_API = r"C:\Program Files\Siemens\Automation\Portal V19\PublicAPI\V19"

for _p in [_TIA_BIN_API, _TIA_PUBLIC_API]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import clr
clr.AddReference(os.path.join(_TIA_BIN_API,    "Siemens.Engineering.Contract.dll"))
clr.AddReference(os.path.join(_TIA_PUBLIC_API, "Siemens.Engineering.dll"))

import Siemens.Engineering as _eng
from Siemens.Engineering import TiaPortal, TiaPortalProcess
from Siemens.Engineering.HW.Features import SoftwareContainer
from Siemens.Engineering.SW import PlcSoftware
from Siemens.Engineering.SW.Blocks import (
    PlcBlock, PlcBlockGroup, PlcBlockUserGroup, FB, FC, OB, GlobalDB, InstanceDB, ArrayDB
)
from Siemens.Engineering.SW.Tags import PlcTagTable, PlcTagTableGroup
from Siemens.Engineering.SW.Types import PlcTypeGroup
from Siemens.Engineering.Compiler import ICompilable


# ── Helpers internes ─────────────────────────────────────────────────────────

def _collect_blocks(group, result=None):
    """Récupère récursivement tous les blocs d'un groupe et ses sous-groupes."""
    if result is None:
        result = []
    for block in group.Blocks:
        result.append(block)
    for subgroup in group.Groups:
        _collect_blocks(subgroup, result)
    return result


def _collect_tag_tables(group, result=None):
    """Récupère récursivement toutes les tables de tags."""
    if result is None:
        result = []
    for table in group.TagTables:
        result.append(table)
    for subgroup in group.Groups:
        _collect_tag_tables(subgroup, result)
    return result


# ── Classe principale ─────────────────────────────────────────────────────────

class TiaSession:
    """
    Gère la connexion à une instance TIA Portal et expose des opérations
    haut niveau sur les projets, appareils et programmes PLC.

    Utilisation typique :
        with TiaSession() as tia:
            project = tia.get_project()
            blocks  = tia.get_all_blocks(project)
    """

    def __init__(self):
        self._portal = None

    # ── Connexion ─────────────────────────────────────────────────────────────

    def connect(self, pid: int = None) -> "TiaSession":
        """Se connecte à TIA Portal (à l'instance pid, ou à la première trouvée)."""
        instances = TiaPortal.GetProcesses()
        if len(instances) == 0:
            raise RuntimeError("Aucune instance TIA Portal en cours d'exécution.")

        target = None
        if pid:
            for inst in instances:
                if inst.Id == pid:
                    target = inst
                    break
            if target is None:
                raise RuntimeError(f"Aucune instance TIA Portal avec PID {pid}.")
        else:
            target = instances[0]

        print(f"[TIA] Connexion au PID {target.Id}...")
        self._portal = target.Attach()
        print(f"[TIA] Connecté !")
        return self

    def disconnect(self):
        """Déconnexion propre."""
        if self._portal:
            self._portal.Dispose()
            self._portal = None
            print("[TIA] Déconnecté.")

    def __enter__(self):
        return self.connect()

    def __exit__(self, *args):
        self.disconnect()

    # ── Projet ────────────────────────────────────────────────────────────────

    def get_project(self):
        """Retourne le premier projet ouvert."""
        projects = self._portal.Projects
        if projects.Count == 0:
            raise RuntimeError("Aucun projet ouvert dans TIA Portal.")
        return projects[0]

    def list_devices(self, project=None):
        """Liste tous les appareils du projet."""
        project = project or self.get_project()
        devices = []
        for device in project.Devices:
            devices.append({
                "name":       device.Name,
                "type":       str(device.TypeIdentifier),
                "object":     device,
            })
        return devices

    # ── PLC Software ──────────────────────────────────────────────────────────

    def get_plc_software(self, device) -> PlcSoftware | None:
        """Retourne le PlcSoftware d'un appareil, ou None si ce n'est pas un PLC."""
        dev_obj = device["object"] if isinstance(device, dict) else device
        for item in dev_obj.DeviceItems:
            container = item.GetService[SoftwareContainer]()
            if container and isinstance(container.Software, PlcSoftware):
                return container.Software
        return None

    def find_plcs(self, project=None):
        """Retourne la liste des PLC (nom + PlcSoftware) dans le projet."""
        project = project or self.get_project()
        plcs = []
        for dev in self.list_devices(project):
            sw = self.get_plc_software(dev)
            if sw:
                plcs.append({"name": dev["name"], "software": sw})
        return plcs

    # ── Blocs ─────────────────────────────────────────────────────────────────

    def get_all_blocks(self, plc_software: PlcSoftware) -> list:
        """Récupère tous les blocs (FC, FB, OB, DB…) récursivement."""
        return _collect_blocks(plc_software.BlockGroup)

    def get_blocks_summary(self, plc_software: PlcSoftware) -> list[dict]:
        """Retourne une liste de dicts décrivant chaque bloc."""
        blocks = self.get_all_blocks(plc_software)
        summary = []
        for b in blocks:
            summary.append({
                "name":     b.Name,
                "type":     type(b).__name__,
                "language": str(b.ProgrammingLanguage) if hasattr(b, "ProgrammingLanguage") else "N/A",
                "number":   b.Number if hasattr(b, "Number") else None,
                "object":   b,
            })
        return sorted(summary, key=lambda x: (x["type"], x["number"] or 0))

    def export_block(self, block, export_dir: str) -> str:
        """Exporte un bloc en XML dans export_dir. Retourne le chemin du fichier."""
        os.makedirs(export_dir, exist_ok=True)
        file_path = os.path.join(export_dir, f"{block['name']}.xml")
        from System.IO import FileInfo
        block["object"].Export(FileInfo(file_path), _eng.ExportOptions.WithDefaults)
        return file_path

    # ── Tags ──────────────────────────────────────────────────────────────────

    def get_all_tag_tables(self, plc_software: PlcSoftware) -> list:
        """Récupère toutes les tables de variables récursivement."""
        return _collect_tag_tables(plc_software.TagTableGroup)

    def get_tags_summary(self, plc_software: PlcSoftware) -> list[dict]:
        """Retourne tous les tags de toutes les tables."""
        tags = []
        for table in self.get_all_tag_tables(plc_software):
            for tag in table.Tags:
                tags.append({
                    "table":    table.Name,
                    "name":     tag.Name,
                    "type":     str(tag.DataTypeName),
                    "address":  str(tag.LogicalAddress),
                    "comment":  str(tag.Comment) if tag.Comment else "",
                })
        return tags

    # ── Compilation ───────────────────────────────────────────────────────────

    def compile(self, obj) -> dict:
        """
        Compile un objet (PlcSoftware, bloc, appareil...).
        Retourne {"success": bool, "messages": [...]}
        """
        compilable = obj.GetService[ICompilable]()
        if compilable is None:
            raise RuntimeError(f"L'objet {obj} n'est pas compilable.")
        result = compilable.Compile()
        messages = []
        for msg in result.Messages:
            messages.append({
                "severity": str(msg.Severity),
                "text":     str(msg.Description),
                "path":     str(msg.Path) if hasattr(msg, "Path") else "",
            })
        return {
            "success":  str(result.State) == "Success",
            "state":    str(result.State),
            "messages": messages,
        }
