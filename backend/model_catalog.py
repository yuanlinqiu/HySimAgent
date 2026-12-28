"""Shared model names and stable profile IDs for the local harness configuration."""
import hashlib
import re


def model_names(value):
    items = [value] if isinstance(value, str) else value
    if (not isinstance(items, list) or not items or
            any(not isinstance(name, str) or not name.strip() or
                any(character in name for character in '\n\r\0') for name in items)):
        raise ValueError('model must be a nonempty string or list of model names')
    names = [name.strip() for name in items]
    if len(names) != len(set(names)):
        raise ValueError('model list contains duplicate names')
    return names


def model_profile_id(base, model):
    suffix = re.sub('[^a-z0-9]+', '-', model.lower()).strip('-')
    name = base + '-' + suffix
    if not suffix or len(name) > 64:
        digest = hashlib.sha256((base + '\0' + model).encode()).hexdigest()[:16]
        name = base[:47] + '-' + digest
    return name
