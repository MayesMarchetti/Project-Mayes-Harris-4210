# Schema diagram

![Georgia Outdoors schema](schema.png)

- `schema.png` — the diagram, for reading.
- `schema.svg` — the same diagram as an editable vector file; `schema.png` is a
  screenshot of it.

Every table in `../schema.sql` is shown, with **PK**, **FK** and **UQ** marked,
a line for every foreign key labelled with its `ON DELETE` rule, and
cardinality (`1`, `N`, `0..1`) at each end. Green tables are Mayes's, blue are
Harris's. When `schema.sql` changes, both files here change in the same commit.
