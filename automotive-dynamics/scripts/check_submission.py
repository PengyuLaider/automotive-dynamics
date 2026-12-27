"""只读检查课程文稿与汇报的可见文字。输出提示，具体要求以本次通知为准。"""
from pathlib import Path
import argparse,json,re,sys,zipfile
from xml.etree import ElementTree as ET
def inspect_file(file):
    file=Path(file)
    kind=file.suffix.lower()
    if kind in ('.txt','.md'):
        return file.read_text('utf-8-sig'),{}
    if kind not in ('.docx','.pptx'):raise ValueError('支持 Markdown、TXT、DOCX 或 PPTX。')
    with zipfile.ZipFile(file) as z:
        def paragraphs(name):
            root=ET.fromstring(z.read(name))
            return [''.join(x.text or '' for x in p.findall('.//{*}t')) for p in root.findall('.//{*}p')]
        if kind=='.docx':
            tree=ET.fromstring(z.read('word/document.xml'))
            cols=[int(x.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}num','1')) for x in tree.findall('.//{*}sectPr/{*}cols')]
            return '\n'.join(paragraphs('word/document.xml')),dict(分节栏数=cols or ['未显式标注'],原生公式对象=len(tree.findall('.//{*}oMath')))
        slides=sorted((n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',n)),key=lambda n:int(re.search(r'(\d+)\.xml',n)[1]))
        media=[n for n in z.namelist() if re.match(r'ppt/media/.+\.(mp4|mov|avi|wmv|m4v|webm)$',n,re.I)]
        return '\n'.join('\n'.join(paragraphs(n)) for n in slides),dict(幻灯片文件数=len(slides),包内视频文件数=len(media))
def check(kind,file,recording=None):
    s,meta=inspect_file(file)
    headings=s
    if Path(file).suffix.lower()=='.docx':
        with zipfile.ZipFile(file) as z:
            tree=ET.fromstring(z.read('word/document.xml'))
            headings='\n'.join(''.join(t.text or '' for t in par.findall('.//{*}t')) for par in tree.findall('./{*}body/{*}p'))
    s=re.sub(r'!\[[^\]]*\]\([^\n)]*\)|https?://\S+','',s)
    count=len(re.findall('[一-龥㐀-䶿]',s));length=len(re.sub(r'[\s#*_|\x60]','',s))
    r=dict(材料=Path(file).name,汉字数=count,非空字符估计=length,**meta);notes=[]
    if kind=='video':
        if length<1200:notes.append('全文字符估计少于 1200。')
        notes.append('单独复核讲解正文字数、素材是否齐全和时间码对应关系。')
    if kind=='paper':
        if length<3000 or length>5000:notes.append('全文字符估计超出版面字数目标区间，请用实际版面统计复核。')
        missing=[x for x in ['摘要','关键词','参考文献','结论'] if x not in re.sub(r'\s+','',s)]
        if missing:notes.append('未在文字中定位到 '+'、'.join(missing))
        r['显式数字分级标题数']=len(re.findall(r'(?m)^[ \t#]*\d+(?:\.\d+)+[ \t]*(?=[一-龥A-Za-z])',headings))
        r['方括号文献条目估计']=len(re.findall(r'(?m)^[ \t]*\[\d+\]',s.split('参考文献')[-1]))
        if any(isinstance(x,int) and x>1 for x in meta.get('分节栏数',[])):notes.append('发现多栏分节，检查单栏要求。')
        notes.append('人工核对研究生作业本封面、编号、简化条件、动力学模型、软件、工况、结果、结论、文献真实性和最终 PDF。')
    if kind=='talk':
        if recording:
            p=Path(recording);r['另附文件非空']=p.is_file() and p.stat().st_size>0
        if not r.get('另附文件非空') and not meta.get('包内视频文件数'):notes.append('未检出包内视频，且未指定非空的另附录屏。需核查链接或单独交付件。')
        notes.append('实际播放测试、内容是否为本次仿真录屏、讲稿时长及数据版本另核。')
    r['复核提示']=notes
    r['统计范围']='仅正文可提取文字。包含标题等，自动编号、图片文字和复杂公式可能漏计。不能据此直接判定通过。'
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('kind',choices=['paper','talk','video']);p.add_argument('file');p.add_argument('--recording')
    a=p.parse_args()
    try:print(json.dumps(check(a.kind,a.file,a.recording),ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,zipfile.BadZipFile,ET.ParseError) as e:sys.exit(str(e))
