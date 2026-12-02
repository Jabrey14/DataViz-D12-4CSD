"""Build a portable Tableau Prep flow for the five archived dashboard tables."""

import argparse
import copy
import json
from pathlib import Path
import uuid
from zipfile import ZIP_DEFLATED, ZipFile
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("sample", type=Path, help="Tableau Prep Builder's Superstore.tflx sample")
args = parser.parse_args()
with ZipFile(args.sample) as sample:
    flow = json.loads(sample.read("flow"))
    display = json.loads(sample.read("displaySettings"))
    metadata = sample.read("maestroMetadata")

reader = next(node for node in flow["nodes"].values() if node["nodeType"] == ".v1.LoadCsv")
writer = next(node for node in flow["nodes"].values() if node["nodeType"] == ".v1.WriteToHyper")
connection = flow["connections"][reader["connectionId"]]
flow.update(nodes={}, initialNodes=[], connections={}, connectionIds=[], nodeProperties={}, documentId=str(uuid.uuid4()))
display["flowDisplaySettings"]["flowNodeDisplaySettings"] = {}
display["fieldOrder"]["fieldOrdinals"] = {}
with ZipFile(ROOT / "dashboard/GDP and CO2.twbx") as workbook, ZipFile(ROOT / "flows/Build dashboard data.tflx", "w", ZIP_DEFLATED) as package:
    for i in range(1, 6):
        name = f"data{i}"
        filename = name + ".csv"
        member = "Data/" + filename
        with workbook.open(member) as csv:
            frame = pd.read_csv(csv, dtype={"Observation year": str})
        read_id, write_id, connection_id = (str(uuid.uuid4()) for _ in range(3))
        source, destination, link = map(copy.deepcopy, (reader, writer, connection))
        fields = [{"name": field, "type": "real" if pd.api.types.is_numeric_dtype(frame[field]) else "string", "collation": None} for field in frame]
        source.update(id=read_id, connectionId=connection_id, name=name, fields=fields, charSet="UTF-8")
        source["nextNodes"][0]["nextNodeId"] = write_id
        location = "~/My Tableau Prep Repository/Datasources/" + name
        destination.update(id=write_id, name="Extract " + name, hyperOutputFile=location + ".hyper", tdsOutput=location + ".tds")
        link.update(id=connection_id, name=filename, connectionAttributes={"class": "textscan", "filename": filename})
        flow["nodes"].update({read_id: source, write_id: destination})
        flow["initialNodes"].append(read_id)
        flow["connections"][connection_id] = link
        flow["connectionIds"].append(connection_id)
        for x, node_id in enumerate((read_id, write_id)):
            display["flowDisplaySettings"]["flowNodeDisplaySettings"][node_id] = {
                "position": {"x": x, "y": i - 1},
                "color": {"hexCss": "#3D7FA6", "rgba": ["61", "127", "166", "1"]},
            }
        package.writestr(f"Data/{connection_id}/{filename}", workbook.read(member))
    package.writestr("flow", json.dumps(flow))
    package.writestr("displaySettings", json.dumps(display))
    package.writestr("maestroMetadata", metadata)

