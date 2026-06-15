"""Pure transforms: raw API JSON -> schema-shaped row dicts. No HTTP, no DB.

This is the most testable and highest-value layer. Every function here takes a
dict/list and returns dict(s) ready for load/. Test with saved fixtures.
"""
