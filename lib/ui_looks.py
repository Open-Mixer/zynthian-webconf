# -*- coding: utf-8 -*-
# ********************************************************************
# ZYNTHIAN PROJECT: Zynthian Web Configurator
#
# UI looks: the presets zynthian-sys ships in config/ui-looks, one file
# per look, generated from omx-panel's skins (`omx-panel skin --library tk`)
# and pinned. A look is every ZYNTHIAN_UI_* its file exports: the drawing
# (ZYNTHIAN_UI_LOOK), the colours, the font and the Tk geometry tokens.
# The preset the UI page shows is derived from the current settings (the
# look they all match, else Custom); choosing another one writes it whole.
#
# This program is free software; you can redistribute it and/or
# modify it under the terms of the GNU General Public License as
# published by the Free Software Foundation; either version 2 of
# the License, or any later version.
# ********************************************************************

import hashlib
import logging
import os
import re

PRESET_FIELD = '_UI_COLOR_PRESET'
CUSTOM_LABEL = 'Custom (the colours below)'

_EXPORT = re.compile(r'^export ([A-Z0-9_]+)="([^"]*)"$')
_TITLE = re.compile(r'^# ([^:]+)')
_PIN = re.compile(r'^# pin sha256:([0-9a-f]{64})\b')
_UI = re.compile(r'^ZYNTHIAN_UI_[A-Z0-9_]+$')


def looks_dir(sys_dir=None):
    return os.path.join(sys_dir or os.environ.get('ZYNTHIAN_SYS_DIR', '/zynthian/zynthian-sys'), 'config', 'ui-looks')


def read_look(path):
    """(title, {key: value}) of one look file, or None when its pin does not verify: the sha256 of its
    KEY=value lines in order, one per line, as the generator writes it (zynthian-sys tests/ui-looks-check.sh)."""
    title, pin, lines, values = None, None, [], {}
    with open(path) as f:
        for line in f:
            line = line.rstrip('\n')
            if title is None:
                m = _TITLE.match(line)
                title = m.group(1).strip() if m else os.path.basename(path)[:-3]
            m = _PIN.match(line)
            if m:
                pin = m.group(1)
            m = _EXPORT.match(line)
            if m:
                lines.append('%s=%s\n' % m.groups())
                values[m.group(1)] = m.group(2)
    if pin is None or hashlib.sha256(''.join(lines).encode()).hexdigest() != pin:
        logging.warning('%s: its pin does not verify; not offered as a look', path)
        return None
    return title, {k: v for k, v in values.items() if _UI.match(k)}


def read_looks(sys_dir=None):
    """{name: {'title', 'values'}} for every look file whose pin verifies; its values are every ZYNTHIAN_UI_*
    variable it exports: the keys are the file's, never a list of this module's."""
    looks = {}
    d = looks_dir(sys_dir)
    try:
        names = sorted(f for f in os.listdir(d) if f.endswith('.sh'))
    except OSError:
        return looks
    for fname in names:
        look = read_look(os.path.join(d, fname))
        if look:
            looks[fname[:-3]] = {'title': look[0], 'values': look[1]}
    return looks


def look_keys(looks):
    """Every key some look sets, in the order the files give them: what the page reads and writes as the look."""
    keys = []
    for name in sorted(looks):
        keys += [k for k in looks[name]['values'] if k not in keys]
    return keys


def current_preset(looks, current):
    """The look every one of its values matches, else '' (Custom)."""
    for name, look in looks.items():
        if all(current.get(k) == v for k, v in look['values'].items()):
            return name
    return ''


def preset_field(looks, current):
    """The UI page's select: Custom, then each look by its title."""
    options = [''] + sorted(looks)
    labels = {'': CUSTOM_LABEL}
    labels.update({name: look['title'] for name, look in looks.items()})
    return {
        'type': 'select',
        'title': 'Colour preset',
        'value': current_preset(looks, current),
        'options': options,
        'option_labels': labels,
    }


def apply_preset(looks, chosen, current, arguments):
    """When `chosen` is a look other than the one the current settings match, put the whole look in the posted
    arguments: every value its file sets, and an empty value for each key another look sets and it does not (no
    token of the look before stays behind). Otherwise leave the fields as they were posted."""
    if chosen not in looks or chosen == current_preset(looks, current):
        return
    values = looks[chosen]['values']
    for k in look_keys(looks):
        arguments[k] = [values.get(k, '')]
