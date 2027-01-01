"""Inert KiCad layouts and Intel HEX on projects only."""
from alembic import op
import sqlalchemy as sa

revision = "0023_board_assets"
down_revision = "0022_hardware"
branch_labels = depends_on = None


def change(expanded):
    types = "'3d_model', 'image'" + (", 'pcb', 'firmware'" if expanded else "")
    formats = "'stl', '3mf', 'glb', 'jpg', 'png', 'webp'" + (", 'kicad_pcb', 'hex'" if expanded else "")
    with op.batch_alter_table("project_assets") as batch:
        for field, values in (("asset_type", types), ("format", formats)):
            name = f"ck_project_assets_{field}_valid"
            batch.drop_constraint(name, type_="check")
            batch.create_check_constraint(name, f"{field} IN ({values})")


def upgrade():
    change(True)


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM project_assets WHERE asset_type IN ('pcb','firmware')")):
        raise RuntimeError("Cannot downgrade with electronic assets")
    change(False)
