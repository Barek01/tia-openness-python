---
name: tia-portal
description: >
  Expert skill for interacting with Siemens TIA Portal V19 via Python and the
  Openness API. Use this skill whenever the user wants to read, analyze, modify,
  export, compile, or automate anything in TIA Portal — including PLC blocks
  (FC, FB, OB, DB), tag tables, HMI screens, devices, network configuration, or
  variateurs. Also trigger for requests like "montre-moi les blocs du PLC",
  "exporte les FC en XML", "liste les variables", "compile le programme",
  "quel est le contenu de ce DB", "analyse mon projet TIA", or any task that
  requires reading from or writing to an open TIA Portal project. Always use
  this skill when TIA Portal, TIA Openness, SIMATIC, PLC Siemens, or automation
  Siemens are mentioned in the context of programmatic access or automation.
---

# TIA Portal Openness — Skill

Tu travailles sur un PC Windows avec **TIA Portal V19** et un module Python dédié (`tia_openness.py`) qui encapsule l'API Openness.

## Environnement

| Élément | Valeur |
|---------|--------|
| Python | `C:\Users\TIA\AppData\Local\Programs\Python\Python312\python.exe` |
| Module TIA | `C:\Users\TIA\Documents\Claude\tia_openness.py` |
| DLL principale | `C:\Program Files\Siemens\Automation\Portal V19\PublicAPI\V19\Siemens.Engineering.dll` |
| DLL contrat | `C:\Program Files\Siemens\Automation\Portal V19\Bin\PublicAPI\Siemens.Engineering.Contract.dll` |

## Règle d'or : lancer les scripts Python

**TOUJOURS** utiliser cette forme — le flag `PYTHONUTF8` est obligatoire sinon les caractères accentués plantent :

```powershell
$env:PYTHONUTF8 = "1"
$py = "C:\Users\TIA\AppData\Local\Programs\Python\Python312\python.exe"
& $py "C:\Users\TIA\Documents\Claude\mon_script.py" 2>&1
```

Utilise `run_in_background: true` dès que l'opération peut prendre plus de 5 secondes (connexion TIA, compilation, export…).

**⚠️ TOUJOURS avertir l'utilisateur** qu'une popup de confirmation de sécurité va apparaître dans TIA Portal et qu'il doit cliquer **Oui** dans les 30 secondes — sinon la connexion timeout.

## Module tia_openness.py — API de référence

```python
from tia_openness import TiaSession

# Connexion via context manager (recommandé)
with TiaSession() as tia:
    project = tia.get_project()           # Premier projet ouvert
    devices = tia.list_devices(project)   # Liste des appareils
    plcs    = tia.find_plcs(project)      # PLCs seulement

    # Blocs
    sw     = plcs[0]["software"]
    blocks = tia.get_blocks_summary(sw)   # Liste de dicts [{name, type, language, number, object}]

    # Export d'un bloc en XML
    path   = tia.export_block(blocks[0], r"C:\Export")

    # Variables (tags)
    tags   = tia.get_tags_summary(sw)     # Liste de dicts [{table, name, type, address, comment}]

    # Compilation
    result = tia.compile(sw)              # {"success": bool, "state": str, "messages": [...]}
```

### Structure d'un bloc (dict)
```python
{
    "name":     "MACHINE_1",          # Nom du bloc
    "type":     "FC",                 # FB | FC | OB | GlobalDB | InstanceDB | ArrayDB
    "language": "LAD",                # LAD | SCL | FBD | F_LAD | DB
    "number":   1,                    # Numéro du bloc
    "object":   <PlcBlock>            # Objet .NET brut pour opérations avancées
}
```

### Structure d'un tag (dict)
```python
{
    "table":   "Default tag table",   # Table de variables
    "name":    "AlwaysTRUE",          # Nom du tag
    "type":    "Bool",                # Type de données
    "address": "%M1.2",               # Adresse mémoire
    "comment": ""                     # Commentaire
}
```

## Workflows courants

### 1. Lister les blocs du PLC
Utilise `get_blocks_summary()` et présente le résultat groupé par type (FB, FC, OB, DB) dans un tableau avec numéro, nom et langage.

### 2. Exporter des blocs en XML
Filtre par type : `[b for b in tia.get_all_blocks(sw) if isinstance(b, FC)]` puis appelle `block.Export(FileInfo(path), ExportOptions.WithDefaults)`. Crée le dossier avec `os.makedirs(..., exist_ok=True)`.

### 3. Analyser les variables
Utilise `get_tags_summary()` puis filtre selon la demande. Ex. sorties : `[t for t in tags if t["address"].startswith("%Q")]`.

### 4. Compilation
Passe le `software` object à `tia.compile(sw)`. Présente les messages filtrés par sévérité.

### 5. Opérations avancées (API .NET brute)
Quand `tia_openness.py` ne couvre pas un besoin, accède à l'objet .NET via `block["object"]`. Consulte `references/api_avancee.md` pour les patterns .NET directs.

## Pièges connus

| Piège | Solution |
|-------|----------|
| Caractères UTF-8 cassés | **Toujours** `$env:PYTHONUTF8 = "1"` + `sys.stdout.reconfigure(encoding='utf-8')` |
| Timeout de connexion | L'utilisateur **doit** cliquer Oui dans la popup TIA Portal dans les 30s — toujours le prévenir |
| Blocs dans sous-groupes | `get_all_blocks()` parcourt récursivement — ne jamais utiliser `BlockGroup.Blocks` directement |
| `portal.Dispose()` oublié | Toujours utiliser le context manager `with TiaSession() as tia:` |
| DLL Contract manquante | Doit être chargée en premier — déjà géré dans `tia_openness.py` |

## Format de réponse à l'utilisateur

- Présente les blocs sous forme de **tableau** groupé par type
- Présente les tags avec adresse, type et nom alignés
- Indique toujours le **nombre total** d'éléments trouvés
- **Toujours** prévenir de la popup avant de lancer le script
- Après chaque opération réussie, propose la suite logique
