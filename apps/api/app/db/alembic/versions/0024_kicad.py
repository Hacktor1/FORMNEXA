"""Extend project-only PCB formats with schematics and footprints."""
from alembic import op
import sqlalchemy as sa

revision = "0024_kicad"
down_revision = "0023_board_assets"
branch_labels = depends_on = None


def change(expand):
    formats = "'stl','3mf','glb','jpg','png','webp','kicad_pcb','hex'"
    if expand:
        formats += ",'kicad_sch','kicad_mod'"
    with op.batch_alter_table("project_assets") as batch:
        name = "ck_project_assets_format_valid"
        batch.drop_constraint(name, type_="check")
        batch.create_check_constraint(name, f"format IN ({formats})")


def upgrade():
    change(True)


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM project_assets WHERE format IN ('kicad_sch','kicad_mod')")):
        raise RuntimeError("Cannot downgrade while schematic or footprint files exist")
    change(False)
