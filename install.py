from pathlib import Path
import os, shutil, tempfile, hashlib
from datetime import datetime

base = Path(__file__).resolve().parent
name = 'clarify-intent'
source = base / 'skills' / name
def install(home, codex):
    rules = codex / 'AGENTS.md'
    dest = home / '.agents' / 'skills' / name
    if (codex / 'AGENTS.override.md').exists():
        raise RuntimeError('发现 AGENTS.override.md，请先检查优先级，未更改配置。')
    files = ['SKILL.md', 'agents/openai.yaml']
    def matches():
        return all((dest/f).is_file() and (dest/f).read_bytes()==(source/f).read_bytes() for f in files)
    skill = dest/'SKILL.md'
    migrate = dest.exists() and not matches()
    if migrate and not (
        skill.is_file() and hashlib.sha256(skill.read_bytes()).hexdigest() in {
        '6fa03c3b919f1c0271ff657aa5da57bb6dc2db8bb5827d4c3ae34047106d2519',
        '4182e43dd3822e0bf569cf0a39f19254f87675a7b8934a998f00a6c0c4efe881', '6e535fc5022782a422a38f02e14f41c0eb4eca2f19bc26487809956c211670c7', '1e8d1e2d96dcedeebd95d54b3e12a5878cf25893ded084c4e75c0a8408ef3ce4', '927f6a9a15e7fbbb12f5fa9fcaf12b9ab97574d2b5d1b665a44585944db05c15'}
        and (dest/files[1]).is_file() and (dest/files[1]).read_bytes()==(source/files[1]).read_bytes()
    ):
        raise RuntimeError('存在不同的同名技能，已停止以保留原文件。')
    skill_old = skill.read_bytes() if migrate else None
    old = rules.read_bytes() if rules.exists() else b''
    begin = '<!-- gwq-dev-stack:begin -->'
    end_dev = '<!-- gwq-dev-stack:end -->'
    template = (base/'AGENTS.md').read_text(encoding='utf-8').strip()
    if template.count(begin) != 1 or template.count(end_dev) != 1 or not template.endswith(end_dev):
        raise RuntimeError('开发规则模板不完整。')
    body, _, tail = template.partition(begin)
    body = body.strip()
    dev = begin + tail
    header = '<!-- clarify-intent begin -->'
    footer = '<!-- clarify-intent end -->'
    section = header+'\n'+body+'\n'+footer
    known = {'15860e8f6a1ff284528c8e388d3edb298864f4605f1618a31e45dd29195e4b46',
             'a1df7ec8349f526c40abbe6f6ddf8a3b3e759726fe15a3bf64daeb42fe2f211c',
             '0ec066aa09296720d74fe33017dde5f3cb6976a45260b58f13d9398525305420', 'baa6d6ed68c05d662f27bf90f3b84ffd7fdd0e4852e3ca60507b7df1e782f506', '59952a20761c54403b3db83acde4b52991a907573623d7b56fa78aca973d1e28', '416d5fef41310689fd7dfc6829d0a7f96f32ca562a15e3c353bd551373cac491'}
    raw = old.decode('utf-8')
    text = raw.replace('\r\n','\n')
    if rules.is_symlink() or '\x00' in raw:
        raise RuntimeError('请检查规则文件的链接或编码，未覆盖。')
    has_dev = begin in text or end_dev in text
    if has_dev:
        if text.count(begin) != 1 or text.count(end_dev) != 1 or dev not in text:
            raise RuntimeError('开发规则标记异常或内容不同，未覆盖。')
    elif '## 软件开发技术选型与本地运行规则' in text:
        raise RuntimeError('发现无标记的开发规则，未覆盖。')
    updated = old
    if header in text or footer in text:
        if text.count(header)!=1 or text.count(footer)!=1:
            raise RuntimeError('规则标记不完整或重复，未覆盖。')
        if text.index(header) >= text.index(footer) or (has_dev and text.index(header) < text.index(begin) < text.index(footer)):
            raise RuntimeError('规则标记顺序异常或嵌套，未覆盖。')
        existing = text.partition(header)[2].partition(footer)[0].strip()
        if hashlib.sha256(existing.encode()).hexdigest() in known:
            start = raw.index(header)
            end = raw.index(footer)+len(footer)
            newline = '\r\n' if '\r\n' in raw[start:end] else '\n'
            updated = (raw[:start]+section.replace('\n',newline)+raw[end:]).encode()
        elif section not in text:
            raise RuntimeError('检测到手动修改的规则，未覆盖。')
    elif body not in text:
        if '# 自动需求分析与提示词优化' in text or '# V3.0 自动需求分析' in text or '# V4.0 需求澄清' in text or '# V4.1 需求澄清' in text or '# V4.2 需求澄清' in text or '# V4.3 需求澄清' in text:
            raise RuntimeError('发现无标记的旧规则，未覆盖。')
        updated = old+(b'\n\n' if old else b'')+(section+'\n').encode()
    if not has_dev:
        newline = '\r\n' if '\r\n' in raw else '\n'
        updated += (newline + dev.replace('\n', newline) + newline).encode()
    codex.mkdir(parents=True,exist_ok=True)
    if not dest.exists():
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            staged=Path(tmp)/name
            shutil.copytree(source,staged)
            staged.rename(dest)
    if updated != old:
        if rules.exists():
            backup=codex/('AGENTS.md.bak-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
            shutil.copy2(rules,backup)
            print('已备份',backup)
        with tempfile.TemporaryDirectory(dir=codex) as tmp:
            staged=Path(tmp)/'AGENTS.md'
            staged.write_bytes(updated)
            if (rules.read_bytes() if rules.exists() else b'') != old:
                raise RuntimeError('配置已变化，请重新运行。')
            staged.replace(rules)
    if migrate:
        backup=codex/('clarify-intent.md.bak-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        shutil.copy2(skill,backup)
        print('已备份',backup)
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            staged=Path(tmp)/'SKILL.md'
            staged.write_bytes((source/'SKILL.md').read_bytes())
            if skill.read_bytes()!=skill_old:
                raise RuntimeError('技能已变化，已停止覆盖。')
            staged.replace(skill)
    if not matches() or rules.read_bytes()!=updated or not all(part in rules.read_text(encoding='utf-8-sig') for part in (body, dev)):
        raise RuntimeError('写入后校验失败')
    print('V4.3 + 开发规则 V1.0 安装并校验成功',rules,dest,sep='\n')

if __name__=='__main__':
    home=Path.home()
    install(home,Path(os.getenv('CODEX_HOME') or home/'.codex'))
