"""YAML reads that preserve SafeLoader semantics and reject ambiguous mappings."""
from __future__ import annotations

import yaml
from yaml.constructor import ConstructorError

# The C implementation is important for the archive's hundreds of MB of YAML.
# Fall back to the Python safe reader without changing the data contract.
SafeBaseLoader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


class StrictSourceLoader(SafeBaseLoader):
    """Reject duplicate keys rather than silently overwriting the earlier value."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            # Merge keys can introduce implicit overrides. The archive has no
            # need for them and does not permit ambiguous inherited mappings.
            if key_node.tag == "tag:yaml.org,2002:merge":
                raise ConstructorError(None, None, "YAML merge keys are not permitted", key_node.start_mark)
            key = self.construct_object(key_node, deep=deep)
            try:
                duplicate = key in seen
                seen.add(key)
            except TypeError as error:
                raise ConstructorError(None, None, "Unhashable YAML key", key_node.start_mark) from error
            if duplicate:
                raise ConstructorError(None, None, f"Duplicate YAML key: {key!r}", key_node.start_mark)
        return super().construct_mapping(node, deep=deep)


def load_yaml_text(text: str):
    """Use the same safe scalar interpretation as PyYAML's ordinary safe_load."""
    return yaml.load(text, Loader=StrictSourceLoader)
