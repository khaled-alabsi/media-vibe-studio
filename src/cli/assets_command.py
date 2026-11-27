"""`fetch-assets` downloads the voices, the TTS model and the font once; `export-schemas` writes the answer schemas."""

from __future__ import annotations

import argparse
import urllib.error

from services import asset_fetch_service
from services import schema_export_service
from services import tool_index_service
from services import web_template_catalogue_service
from utils import display_path_utils

__all__ = ["cmd_fetch_assets", "cmd_export_schemas"]


def cmd_export_schemas(args: argparse.Namespace) -> int:
    """Write the JSON Schema of every model answer into `schemas/`, the web templates' instructions from their
    contracts, and the index of every tool by use case."""

    for path in [*schema_export_service.export_schemas(), *web_template_catalogue_service.write_catalogues(),
                 *tool_index_service.write_tool_index()]:
        args.logger.info(f"  wrote {display_path_utils.render_path(path)}")

    return 0


def cmd_fetch_assets(args: argparse.Namespace) -> int:
    """Fetch what is missing; exit 0 when every asset is on disk and matches its checksum, 1 otherwise."""

    image_model_names = None
    if args.image_models is not None:
        image_model_names = [name.strip() for name in args.image_models.split(",")
                             if name.strip() and name.strip() != "none"]
    try:
        fetched = asset_fetch_service.fetch_assets(report=args.logger.info, image_model_names=image_model_names)
    except KeyError as unknown:                                 # an image model name the list does not hold
        args.logger.error(f"fetch-assets failed: {unknown.args[0]}")
        return 1
    except (urllib.error.URLError, OSError, RuntimeError) as failed:
        args.logger.error(f"fetch-assets failed: {failed}")
        return 1
    still_missing = asset_fetch_service.list_missing_assets()
    if still_missing:
        args.logger.error(f"still missing: {', '.join(asset.target for asset in still_missing)}")
        return 1
    args.logger.info(f"assets ready ({fetched} fetched, {len(asset_fetch_service.ASSET_FILES)} on disk)")

    return 0
