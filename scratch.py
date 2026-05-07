import re

with open('app.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Def SVGs
logo_svg = '<svg width=\"24\" height=\"24\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#7c3aed\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><polygon points=\"13 2 3 14 12 14 11 22 21 10 12 10 13 2\"/></svg>'
search_svg = '<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" style=\"vertical-align:-3px;margin-right:2px;\"><circle cx=\"11\" cy=\"11\" r=\"8\"/><line x1=\"21\" y1=\"21\" x2=\"16.65\" y2=\"16.65\"/></svg>'
agent_svg = '<svg width=\"16\" height=\"16\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#a78bfa\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" style=\"vertical-align:-3px;margin-right:4px;\"><rect x=\"4\" y=\"4\" width=\"16\" height=\"16\" rx=\"2\" ry=\"2\"/><rect x=\"9\" y=\"9\" width=\"6\" height=\"6\"/><line x1=\"9\" y1=\"1\" x2=\"9\" y2=\"4\"/><line x1=\"15\" y1=\"1\" x2=\"15\" y2=\"4\"/><line x1=\"9\" y1=\"20\" x2=\"9\" y2=\"23\"/><line x1=\"15\" y1=\"20\" x2=\"15\" y2=\"23\"/><line x1=\"20\" y1=\"9\" x2=\"23\" y2=\"9\"/><line x1=\"20\" y1=\"14\" x2=\"23\" y2=\"14\"/><line x1=\"1\" y1=\"9\" x2=\"4\" y2=\"9\"/><line x1=\"1\" y1=\"14\" x2=\"4\" y2=\"14\"/></svg>'
success_svg = '<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#10b981\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" style=\"vertical-align:-3px;margin-right:4px;\"><path d=\"M22 11.08V12a10 10 0 1 1-5.93-9.14\"/><polyline points=\"22 4 12 14.01 9 11.01\"/></svg>'
error_svg = '<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#ef4444\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" style=\"vertical-align:-3px;margin-right:4px;\"><circle cx=\"12\" cy=\"12\" r=\"10\"/><line x1=\"15\" y1=\"9\" x2=\"9\" y2=\"15\"/><line x1=\"9\" y1=\"9\" x2=\"15\" y2=\"15\"/></svg>'
clock_svg = '<svg width=\"16\" height=\"16\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#f59e0b\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" style=\"vertical-align:-3px;margin-right:4px;\"><circle cx=\"12\" cy=\"12\" r=\"10\"/><polyline points=\"12 6 12 12 16 14\"/></svg>'
grid_svg = '<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#3b82f6\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" style=\"vertical-align:-3px;margin-right:4px;\"><rect x=\"3\" y=\"3\" width=\"7\" height=\"7\"/><rect x=\"14\" y=\"3\" width=\"7\" height=\"7\"/><rect x=\"14\" y=\"14\" width=\"7\" height=\"7\"/><rect x=\"3\" y=\"14\" width=\"7\" height=\"7\"/></svg>'
shield_svg = '<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#10b981\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" style=\"vertical-align:-3px;margin-right:4px;\"><path d=\"M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z\"/></svg>'
arrow_svg = '<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#7c3aed\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" style=\"vertical-align:-5px;\"><line x1=\"7\" y1=\"17\" x2=\"17\" y2=\"7\"/><polyline points=\"7 7 17 7 17 17\"/></svg>'

# Simple string replaces
text = text.replace('?&nbsp;', f'{logo_svg}&nbsp;')
text = text.replace('??', shield_svg)
text = text.replace('? PROJECTED OUTCOME — APPLICATION APPROVED', f'{success_svg} PROJECTED OUTCOME — APPLICATION APPROVED')
text = text.replace('? APPLICATION APPROVED — No Remediation Required', f'{success_svg} APPLICATION APPROVED — No Remediation Required')
text = text.replace('Feasibility verified ?', f'Feasibility verified ?') # wait, I just let this be or use check SVG? I can just replace the header ones as they have explicit names

text = text.replace('? PROJECTED OUTCOME — PATH NOT FOUND', f'{error_svg} PROJECTED OUTCOME — PATH NOT FOUND')
text = text.replace('? No Realistic Path Found', f'{error_svg} No Realistic Path Found')

text = text.replace('?', clock_svg)

# Replace the button emojis by stripping them
text = text.replace('tab1, tab2 = st.tabs([\"?  Agent Workspace\", \"??  Operations Dashboard\"])', 
                    'tab1, tab2 = st.tabs([\"Agent Workspace\", \"Operations Dashboard\"])')

# Let's inject search svg directly into the subtext
text = text.replace('Agent will autonomously analyze, simulate<br>', f'{search_svg} Agent will autonomously analyze, simulate<br>')
text = text.replace('analyze = st.button(\"?  ANALYZE WITH AI AGENT\")', 'analyze = st.button(\"ANALYZE WITH AI AGENT\")')

# The analyze all profiles button
text = text.replace('st.button(\"??  Analyze All Test Profiles\")', 'st.button(\"Analyze All Test Profiles\")')

# Agent thinking: let's inject into standby terminal
text = text.replace('<div>// ClearPath AI Credit Remediation Engine</div>', 
                    f'<div>// {agent_svg} ClearPath AI Credit Remediation Engine</div>')

# Arrow
text = text.replace('???????????????&gt;', f'???? {arrow_svg} ????&gt;')

# ?? Profile pin
text = text.replace('?? ', '')

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('app.py successfully modified with SVGs')
