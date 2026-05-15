# TIA Portal Openness V19 — API .NET avancée

## Initialisation (à inclure dans tout script)

```python
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

sys.path.insert(0, r"C:\Program Files\Siemens\Automation\Portal V19\Bin\PublicAPI")
sys.path.insert(0, r"C:\Program Files\Siemens\Automation\Portal V19\PublicAPI\V19")

import clr
clr.AddReference(r"C:\Program Files\Siemens\Automation\Portal V19\Bin\PublicAPI\Siemens.Engineering.Contract.dll")
clr.AddReference(r"C:\Program Files\Siemens\Automation\Portal V19\PublicAPI\V19\Siemens.Engineering.dll")
```

## Namespaces principaux

```python
import Siemens.Engineering as tia
from Siemens.Engineering import TiaPortal, ExportOptions, ImportOptions
from Siemens.Engineering.HW import Device, DeviceItem
from Siemens.Engineering.HW.Features import SoftwareContainer, NetworkInterface
from Siemens.Engineering.SW import PlcSoftware
from Siemens.Engineering.SW.Blocks import FB, FC, OB, GlobalDB, InstanceDB, PlcBlockGroup
from Siemens.Engineering.SW.Tags import PlcTag, PlcTagTable
from Siemens.Engineering.SW.Types import PlcType
from Siemens.Engineering.Compiler import ICompilable
from System.IO import FileInfo, DirectoryInfo
```

## Opérations Hardware (appareils, réseau)

```python
# Lister les interfaces réseau d'un appareil
for item in device.DeviceItems:
    net_iface = item.GetService[NetworkInterface]()
    if net_iface:
        for node in net_iface.Nodes:
            print(node.GetAttribute("Address"))  # Adresse IP

# Accéder aux propriétés d'un appareil
device.GetAttribute("Name")
device.GetAttribute("TypeIdentifier")
```

## Opérations Blocs (avancé)

```python
# Export XML d'un bloc
block.Export(FileInfo(r"C:\export\MonBloc.xml"), ExportOptions.WithDefaults)

# Import d'un bloc depuis XML
plc_sw.BlockGroup.Blocks.Import(FileInfo(r"C:\export\MonBloc.xml"), ImportOptions.Override)

# Lire/modifier les attributs d'un bloc
block.GetAttribute("Name")
block.GetAttribute("Number")
block.GetAttribute("ProgrammingLanguage")
block.SetAttribute("Comment", "Mon commentaire")

# Accéder à l'interface (variables) d'un FC/FB
for member in block.Interface.Members:
    print(member.Name, member.Datatype)
```

## Opérations Tags

```python
# Créer une table de tags
new_table = plc_sw.TagTableGroup.TagTables.Create("MaTable")

# Créer un tag
new_tag = new_table.Tags.Create("MonTag", "Bool", "%M10.0")
new_tag.SetAttribute("Comment", "Mon commentaire")
```

## Compilation

```python
from Siemens.Engineering.Compiler import ICompilable

compilable = plc_sw.GetService[ICompilable]()
result = compilable.Compile()
print(f"État : {result.State}")  # Success / Errors / Warnings
for msg in result.Messages:
    print(f"[{msg.Severity}] {msg.Description}")
```

## Bibliothèques

```python
from Siemens.Engineering.Library.MasterCopies import MasterCopy

# Ouvrir une bibliothèque globale
lib = portal.GlobalLibraries.Open(FileInfo(r"C:\MaBiblio.al19"))

# Lister les master copies
for mc in lib.MasterCopyFolder.MasterCopies:
    print(mc.Name)
```

## Références croisées

```python
from Siemens.Engineering.CrossReference import CrossReferenceService

xref = plc_sw.GetService[CrossReferenceService]()
result = xref.Find(block)
for ref in result.SourceObjects:
    print(ref.Object.Name, ref.Locations)
```

## Transactions (modifications en batch)

```python
with portal.ExclusiveAccess("Ma transaction") as transaction:
    # ... modifications ...
    transaction.Commit()
```
