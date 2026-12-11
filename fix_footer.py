import re

path = r"c:\Users\jessi\OneDrive\Desktop\Aircon\aircon\monitor\templates\monitor\base.html"
content = open(path, 'r', encoding='utf-8').read()

# Remove the docs link + bullet from footer, keep only energy conservation span
old = (
    '                <a href="{% url \'documentation\' %}" class="hover:text-blue-600 transition-colors">Scope & Objectives</a>\n'
    '                <span>\u2022</span>\n'
    '                <span class="text-slate-400">Energy Conservation & Efficiency Portal</span>'
)
new = '                <span class="text-slate-400">Energy Conservation & Efficiency Portal</span>'

if old in content:
    content = content.replace(old, new)
    open(path, 'w', encoding='utf-8').write(content)
    print("Footer link removed OK")
else:
    # Try to find and show what's there
    idx = content.find('Scope')
    if idx >= 0:
        print("Found 'Scope' at:", idx)
        print(repr(content[idx-50:idx+200]))
    else:
        print("'Scope' not found at all")
