# TIA Portal Openness — Python Wrapper

Module Python pour interagir avec **Siemens TIA Portal V19** via l'API Openness, avec un skill Claude Code intégré pour automatiser les tâches d'ingénierie.

## Prérequis

| Élément | Version |
|---------|---------|
| TIA Portal | V19 |
| Python | 3.12+ |
| pythonnet | 3.0.5+ |
| Groupe Windows | `Siemens TIA Openness` (requis) |

### Installation

```powershell
# 1. Installer Python (si absent)
winget install Python.Python.3.12 --source winget

# 2. Installer pythonnet
python -m pip install pythonnet

# 3. Ajouter votre compte au groupe Windows Siemens TIA Openness
#    (en tant qu'administrateur)
net localgroup "Siemens TIA Openness" %USERNAME% /add

# 4. Se déconnecter/reconnecter de Windows pour appliquer le changement
```

## Utilisation

### Connexion de base

```python
from tia_openness import TiaSession

# TIA Portal doit être ouvert — une popup de confirmation apparaîtra
with TiaSession() as tia:
    project = tia.get_project()
    print(f"Projet : {project.Name}")
```

### Lister les blocs du PLC

```python
from tia_openness import TiaSession

with TiaSession() as tia:
    plcs = tia.find_plcs()
    for plc in plcs:
        blocks = tia.get_blocks_summary(plc["software"])
        for b in blocks:
            print(f"{b['type']:10s} {b['number']:>4}  {b['name']}")
```

### Exporter les FC en XML

```python
from tia_openness import TiaSession
from Siemens.Engineering.SW.Blocks import FC

with TiaSession() as tia:
    sw = tia.find_plcs()[0]["software"]
    for block in tia.get_all_blocks(sw):
        if isinstance(block, FC):
            path = tia.export_block({"name": block.Name, "object": block}, r"C:\export\FC")
            print(f"Exporté : {path}")
```

### Lire les variables (tags)

```python
from tia_openness import TiaSession

with TiaSession() as tia:
    sw = tia.find_plcs()[0]["software"]
    tags = tia.get_tags_summary(sw)
    for t in tags:
        print(f"{t['address']:15s} {t['type']:15s} {t['name']}")
```

### Compiler le programme

```python
from tia_openness import TiaSession

with TiaSession() as tia:
    sw = tia.find_plcs()[0]["software"]
    result = tia.compile(sw)
    print(f"État : {result['state']}")
    for msg in result["messages"]:
        print(f"  [{msg['severity']}] {msg['text']}")
```

## Lancer les scripts

Toujours utiliser cette commande PowerShell (le flag `PYTHONUTF8` est obligatoire) :

```powershell
$env:PYTHONUTF8 = "1"
& "C:\Users\TIA\AppData\Local\Programs\Python\Python312\python.exe" "mon_script.py"
```

> ⚠️ **Popup TIA Portal** : à chaque connexion, TIA Portal affiche une fenêtre de confirmation de sécurité. Cliquez **Oui** dans les 30 secondes.

## API Reference

### `TiaSession`

| Méthode | Description |
|---------|-------------|
| `connect(pid=None)` | Connexion à TIA Portal |
| `disconnect()` | Déconnexion propre |
| `get_project()` | Retourne le premier projet ouvert |
| `list_devices(project)` | Liste tous les appareils |
| `find_plcs(project)` | Retourne les PLC avec leur logiciel |
| `get_all_blocks(plc_sw)` | Tous les blocs (récursif) |
| `get_blocks_summary(plc_sw)` | Blocs sous forme de liste de dicts |
| `export_block(block, dir)` | Export XML d'un bloc |
| `get_all_tag_tables(plc_sw)` | Toutes les tables de tags (récursif) |
| `get_tags_summary(plc_sw)` | Tags sous forme de liste de dicts |
| `compile(obj)` | Compile un objet TIA Portal |

### Structure d'un bloc

```python
{
    "name":     "MACHINE_1",   # Nom
    "type":     "FC",          # FB | FC | OB | GlobalDB | InstanceDB | ArrayDB
    "language": "LAD",         # LAD | SCL | FBD | F_LAD | DB
    "number":   1,             # Numéro
    "object":   <PlcBlock>     # Objet .NET brut
}
```

### Structure d'un tag

```python
{
    "table":   "Default tag table",
    "name":    "AlwaysTRUE",
    "type":    "Bool",
    "address": "%M1.2",
    "comment": ""
}
```

## DLLs requises

| DLL | Chemin |
|-----|--------|
| `Siemens.Engineering.dll` | `C:\Program Files\Siemens\Automation\Portal V19\PublicAPI\V19\` |
| `Siemens.Engineering.Contract.dll` | `C:\Program Files\Siemens\Automation\Portal V19\Bin\PublicAPI\` |

## Skill Claude Code

Ce repo inclut un skill Claude Code (`skill/SKILL.md`) qui permet à Claude de travailler avec TIA Portal Openness de façon autonome — écrire des scripts, les exécuter, interpréter les résultats.

Pour installer le skill, copiez le dossier `skill/` dans votre répertoire de skills Claude Code.
