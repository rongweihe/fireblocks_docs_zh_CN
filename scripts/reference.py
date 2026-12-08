"""根据公开 OpenAPI 字段渲染静态参数、响应和嵌套模型。"""
import json
import re
from html import escape


def code(value):
    return '<code>' + escape(str(value)) + '</code>'


def shown(value):
    return json.dumps(value, ensure_ascii=False, separators=(', ', ': '))


def model_path(name):
    return '/models/' + (name[0].lower() if name[0].isascii() and name[0].isalpha() else 'other')


def type_html(text, models):
    def token(match):
        name = match.group()
        if name in models:
            return f'<a href="{model_path(name)}#{escape(name)}">{escape(name)}</a>'
        return escape(name)
    return '<code>' + re.sub(r'[A-Za-z_][A-Za-z0-9_]*', token, escape(text)) + '</code>'


def table(labels, rows):
    if not rows:
        return ''
    return ('<table><thead><tr>' + ''.join('<th scope="col">'+escape(k)+'</th>' for k in labels)
            + '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+c+'</td>' for c in row)+'</tr>' for row in rows)
            + '</tbody></table>')


def constraints(field):
    names = {'enum':'可选值','format':'格式','default':'默认值','minimum':'最小值','maximum':'最大值',
             'minLength':'最短长度','maxLength':'最长长度','minItems':'最少元素','maxItems':'最多元素',
             'pattern':'模式','example':'示例'}
    return ' · '.join(zh+' '+code(shown(field[k])) for k, zh in names.items() if k in field)


def structure(schema, models):
    if not isinstance(schema, dict):
        return code(shown(schema))
    if '$ref' in schema:
        return type_html(schema['$ref'].split('/')[-1], models)
    for key, label in [('oneOf','任选一种'),('anyOf','至少一种'),('allOf','全部适用')]:
        if key in schema:
            return label+'（'+' / '.join(structure(s, models) for s in schema[key])+'）'
    if schema.get('type') == 'array':
        return '数组 · '+structure(schema.get('items',{}), models)
    if 'properties' in schema:
        required = set(schema.get('required',[]))
        rows = [(code(k), structure(v, models), '是' if k in required else '否', constraints(v))
                for k, v in schema['properties'].items()]
        return table(('字段','类型','必填','约束与示例'), rows)
    result = code(schema.get('type','object'))
    if isinstance(schema.get('additionalProperties'),dict):
        result += ' · 动态键值 '+structure(schema['additionalProperties'],models)
    return result


def shape(value, models):
    result = type_html(value.get('type',''), models)
    if value.get('mediaType'):
        result += ' · '+code(value['mediaType'])
    if value.get('fields'):
        if value.get('fieldsOf') == 'items':
            result += '<p>数组中每个元素的字段如下。</p>'
        rows = [(code(f['name']), type_html(f.get('type',''),models), '是' if f.get('required') else '否',
                 escape(f.get('description',''))+' '+constraints(f)) for f in value['fields']]
        result += table(('字段','类型','必填','说明与约束'),rows)
    if 'example' in value:
        result += '<details><summary>数据示例</summary><pre><code>'+escape(json.dumps(value['example'],indent=2,ensure_ascii=False))+'</code></pre></details>'
    return result


def endpoint_page(api, models):
    verb, path = api['method'], api['endpoint']
    body = '<p class="endpoint"><b>'+escape(verb)+'</b> '+code(path)+'</p>'
    if api.get('description'):
        body += '<p>'+escape(api['description'])+'</p>'
    if api.get('note'):
        body += '<aside class="callout">'+escape(api['note'])+'</aside>'
    lifecycle = {'ga':'正式可用','ea':'抢先体验','beta':'测试版','deprecated':'已弃用'}.get(api.get('lifecycle'))
    meta = [('操作标识',code(api['operationId']))]
    if lifecycle or api.get('deprecated'):
        meta.append(('生命周期',escape(lifecycle or '已弃用')))
    if api.get('rateLimitCategory'):
        meta.append(('限流类别',code(api['rateLimitCategory'])))
    if api.get('permissions'):
        perms=api['permissions']
        meta.append(('权限',escape('、'.join(perms) if isinstance(perms,list) else str(perms))))
    lifecycle_info = api.get('lifecycleDetails',{})
    for key,label in [('deprecated_at','弃用时间'),('sunset_at','计划停用时间'),('replacement_endpoint','替代端点')]:
        if lifecycle_info.get(key):
            meta.append((label,code(lifecycle_info[key])))
    guide = lifecycle_info.get('migration_guide') or ''
    if guide.startswith('https://'):
        meta.append(('迁移说明','<a href="'+escape(guide,quote=True)+'">查阅迁移指南</a>'))
    body += table(('接口信息','值'),meta)
    if api['parameters']:
        where={'header':'请求头','query':'查询','path':'路径','cookie':'Cookie'}
        rows=[(code(p['name']),escape(where.get(p['location'],p['location'])),type_html(p['type'],models),'是' if p['required'] else '否',
               escape(p.get('description',''))+' '+constraints(p)) for p in api['parameters']]
        body += '<h2 id="parameters">请求参数</h2>'+table(('名称','位置','类型','必填','说明'),rows)
    if api.get('request'):
        body += '<h2 id="request-body">请求体</h2>'+shape(api['request'],models)
    body += '<h2 id="responses">响应</h2>'
    for r in api['responses']:
        body += '<details'+(' open' if r['status'].startswith('2') else '')+'><summary>HTTP '+escape(r['status'])+'</summary>'+shape(r,models)+'</details>'
    return body
