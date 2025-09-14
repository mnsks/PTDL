from django import template

register = template.Library()

@register.filter
def dict_get(dictionary, key):
    """Récupère une valeur dans un dictionnaire par clé"""
    if isinstance(dictionary, dict):
        return dictionary.get(key)
    return None

@register.filter
def get_item(dictionary, key):
    """Alias pour dict_get"""
    return dict_get(dictionary, key)
