"""Read trusted current rules and Run context without oversized inline messages."""
import json
from .tool_contracts import tool

CONTEXT_TOOL = tool('workbench_context',
    'Read paginated rules for this turn, current Run context, or history. History is background only; current values must come from artifacts of the current Run.',
    {'section': {'type':'string','enum':['rules','run','history']},
     'offset': {'type':'integer','minimum':0},
     'max_chars': {'type':'integer','minimum':1,'maximum':20000}}, ['section'])

def read_context(arguments, context):
    if not isinstance(arguments,dict) or set(arguments)-{'section','offset','max_chars'}:
        raise ValueError('Invalid context request')
    section=arguments.get('section')
    if section=='rules':
        text=context.get('_workbench_rules','')
    elif section=='run':
        text=json.dumps({k:v for k,v in context.items() if not k.startswith('_')},ensure_ascii=False)
    elif section=='history':
        text=context.get('_chat_upgrade_history','')
    else:
        raise ValueError('section must be rules, run or history')
    offset,limit=arguments.get('offset',0),arguments.get('max_chars',12000)
    if type(offset) is not int or offset<0 or type(limit) is not int or not 1<=limit<=20000:
        raise ValueError('Invalid context page')
    return dict(section=section,text=text[offset:offset+limit],offset=offset,total_chars=len(text),
                truncated=offset+limit<len(text))
