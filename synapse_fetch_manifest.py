#!/usr/bin/env python3
"""
1. Determines whether the ID is a file or a container (project/folder)
2. Builds a flattened list of all files
3. writes as manifest.tsv
"""
import argparse
import csv
import hashlib
import os
import sys
from pathlib import Path
import pandas as pd
import synapseclient
from synapseclient.models import File, Folder, Project
from synapseclient.operations import get, FileOptions


token_file = Path(snakemake.params.tokenfile).expanduser()
if not token_file.is_file():
    sys.exit(f"Token file not found: {token_file}")


with open(token_file, 'r') as infile:
    token = infile.read().strip()


syn_id_list = ['syn21680862','syn44424185']


def file_record(f, path):
    return {
        "local_id": f.id + '_' + f.file_handle.content_md5,
        "synapse_id": f.id,
        "orig_name": f.name,
        "md5": f.file_handle.content_md5 if f.file_handle else None
    }


def collect_files(container, prefix):
    """Recursively flatten a synced Folder/Project into file records."""
    records = [file_record(f, f"{prefix}/{f.name}") for f in container.files]
    for sub in container.folders:
        records.extend(collect_files(sub, f"{prefix}/{sub.name}"))
    return records


def list_files(syn, root_id):
    """Return a flattened list of file records under root_id (or the file itself)."""
    root = get(
        synapse_id=root_id,
        file_options=FileOptions(download_file=False),
        synapse_client=syn,
    )
    if isinstance(root, File):
        return [file_record(root, root.name)]
    if isinstance(root, (Folder, Project)):
        root.sync_from_synapse(download_file=False, recursive=True, synapse_client=syn)
        return collect_files(root, root.name)
    raise ValueError(f"{root_id} is a {type(root).__name__}; expected file, folder, or project")


syn = synapseclient.Synapse()
syn.login(authToken=token)

records = []

for syn_id in syn_id_list:
    records += list_files(syn, syn_id)


df = pd.DataFrame(records)
df.to_csv(snakemake.output.manifest, index=False, sep='\t')
