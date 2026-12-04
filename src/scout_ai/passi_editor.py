"""Translate the local Passi editor into the simulator's existing base rules."""

from dataclasses import replace

from scout_ai.domain import BaseConfig, GameConfig
from scout_ai.scenarios import PASSI_V1_CANDIDATE_SITES


EXTRA_BASE_IDS = ("C", "D", "E", "G", "H")
ITEM_FIELDS = ("required_items", "consumed_items", "reward_items")


def editor_data(config: GameConfig):
    rules = {base.base_id: {field: sorted(getattr(base, field)) for field in ITEM_FIELDS}
             for base in config.bases}
    catalog = set(config.starting_items)
    for rule in rules.values():
        for items in rule.values():
            catalog.update(items)
    final = next(base for base in config.bases if base.base_id == config.final_base_id)
    return {"items": sorted(catalog), "starting_items": sorted(config.starting_items),
            "rules": rules, "final_prerequisites": sorted(final.prerequisites)}


def names(value, field, allowed=None):
    if not isinstance(value, list) or not all(
            isinstance(name, str) and name and name == name.strip() for name in value):
        raise ValueError(f"Elenco non valido per {field}.")
    values = frozenset(value)
    if len(values) != len(value) or (allowed is not None and not values <= allowed):
        raise ValueError(f"Riferimenti non validi o duplicati per {field}.")
    return values


def configure_bases(config: GameConfig, request: dict) -> GameConfig:
    sites = request.get("bases")
    defaults = {base.base_id: base for base in config.bases}
    allowed_ids = defaults.keys() | set(EXTRA_BASE_IDS)
    if (not isinstance(sites, dict) or not defaults.keys() <= sites.keys() <= allowed_ids
            or not all(site in PASSI_V1_CANDIDATE_SITES for site in sites.values())
            or len(set(sites.values())) != len(sites)):
        raise ValueError("Assegna da 3 a 8 basi, incluse A, B e F, a siti candidati distinti.")
    bases = tuple(replace(defaults[bid], node_id=sites[bid]) if bid in defaults else
                  BaseConfig(bid, sites[bid], duration=2, capacity=1)
                  for bid in (*defaults, *EXTRA_BASE_IDS) if bid in sites)
    config = replace(config, bases=bases)
    if "editor" not in request:
        return config
    editor = request["editor"]
    if not isinstance(editor, dict):
        raise ValueError("Configurazione degli oggetti non valida.")
    catalog = names(editor.get("items"), "catalogo")
    starting = names(editor.get("starting_items"), "dotazione iniziale", catalog)
    prerequisites = names(editor.get("final_prerequisites"), "prove prima di F",
                          sites.keys() - {config.final_base_id})
    rules = editor.get("rules")
    if not isinstance(rules, dict) or rules.keys() != sites.keys():
        raise ValueError("Configura gli oggetti per ogni base attiva.")
    configured = []
    for base in bases:
        rule = rules[base.base_id]
        if not isinstance(rule, dict):
            raise ValueError(f"Regola non valida per {base.base_id}.")
        items = {field: names(rule.get(field), base.base_id, catalog) for field in ITEM_FIELDS}
        if not items["consumed_items"] <= items["required_items"]:
            raise ValueError(f"La base {base.base_id} può consumare solo oggetti richiesti.")
        configured.append(replace(base, **items, prerequisites=(
            prerequisites if base.base_id == config.final_base_id else base.prerequisites)))
    return replace(config, starting_items=starting, bases=tuple(configured))
