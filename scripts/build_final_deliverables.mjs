import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';

const root = process.cwd();
const resultsDir = path.join(root, 'results');
const articlePath = path.join(resultsDir, 'research_paper_article.md');
const article = await fs.readFile(articlePath, 'utf8');
const esc = (s='') => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const emu = inches => Math.round(inches * 914400);
const notes = {
  1: 'niladriroy0. “Distributed System Architecture Stress & Failure.” Kaggle dataset page. https://www.kaggle.com/datasets/niladriroy0/distributed-system-architecture-stress-and-failure. Dataset details and license were reported by the user; the generator and label rule were not independently verified.',
  2: 'Wilson, Edwin B. “Probable Inference, the Law of Succession, and Statistical Inference.” Journal of the American Statistical Association 22, no. 158 (1927): 209–212. https://doi.org/10.1080/01621459.1927.10502953.',
  3: 'Pedregosa, Fabian, et al. “Scikit-learn: Machine Learning in Python.” Journal of Machine Learning Research 12 (2011): 2825–2830. https://jmlr.org/papers/v12/pedregosa11a.html.',
  4: 'Efron, Bradley, and Robert J. Tibshirani. An Introduction to the Bootstrap. New York: Chapman & Hall, 1993.'
};

// DOCX Open XML generation. The document source is the adjacent Markdown article.
function inlineRuns(text) {
  const out=[];
  const re=/\[\^(\d+)\]|\*\*(.+?)\*\*|`([^`]+)`/g;
  let pos=0, m;
  while ((m=re.exec(text))!==null) {
    if (m.index>pos) out.push(`<w:r><w:t xml:space="preserve">${esc(text.slice(pos,m.index))}</w:t></w:r>`);
    if (m[1]) out.push(`<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:id="${Number(m[1])}"/></w:r>`);
    else if (m[2]) out.push(`<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">${esc(m[2])}</w:t></w:r>`);
    else out.push(`<w:r><w:rPr><w:rStyle w:val="CodeChar"/></w:rPr><w:t xml:space="preserve">${esc(m[3])}</w:t></w:r>`);
    pos=re.lastIndex;
  }
  if (pos<text.length) out.push(`<w:r><w:t xml:space="preserve">${esc(text.slice(pos))}</w:t></w:r>`);
  return out.join('');
}
function para(text, style='Normal', extra='') {
  return `<w:p><w:pPr><w:pStyle w:val="${style}"/>${extra}</w:pPr>${inlineRuns(text)}</w:p>`;
}
function listPara(text, numId) {
  return `<w:p><w:pPr><w:pStyle w:val="Normal"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="${numId}"/></w:numPr></w:pPr>${inlineRuns(text)}</w:p>`;
}
function tableXml(rows) {
  const cols=Math.max(...rows.map(r=>r.length));
  const width=Math.floor(9360/cols);
  const grid=Array(cols).fill(0).map(()=>`<w:gridCol w:w="${width}"/>`).join('');
  const borders=`<w:tblBorders><w:top w:val="single" w:sz="4" w:color="D9E1F2"/><w:left w:val="single" w:sz="4" w:color="D9E1F2"/><w:bottom w:val="single" w:sz="4" w:color="D9E1F2"/><w:right w:val="single" w:sz="4" w:color="D9E1F2"/><w:insideH w:val="single" w:sz="4" w:color="D9E1F2"/><w:insideV w:val="single" w:sz="4" w:color="D9E1F2"/></w:tblBorders>`;
  const body=rows.map((row,ri)=>`<w:tr>${Array(cols).fill(0).map((_,ci)=>{
    const value=row[ci]??'';
    const shade=ri===0?'D9EAF7':(ri%2===0?'F5F8FC':'FFFFFF');
    return `<w:tc><w:tcPr><w:tcW w:w="${width}" w:type="dxa"/><w:shd w:fill="${shade}"/><w:vAlign w:val="top"/></w:tcPr>${para(value,ri===0?'TableHeader':'TableText')}</w:tc>`;
  }).join('')}</w:tr>`).join('');
  return `<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblLayout w:type="fixed"/>${borders}<w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>${grid}</w:tblGrid>${body}</w:tbl>`;
}
function parseMarkdown(md) {
  const lines=md.split(/\r?\n/); let out=[], i=0, pbuf=[];
  const flush=()=>{ if(pbuf.length){ out.push(para(pbuf.join(' '))); pbuf=[]; } };
  while(i<lines.length){
    const line=lines[i];
    if(!line.trim()){flush();i++;continue;}
    if(line.startsWith('|')){
      flush(); const rows=[];
      while(i<lines.length&&lines[i].startsWith('|')){
        const cells=lines[i].trim().replace(/^\|/,'').replace(/\|$/,'').split('|').map(x=>x.trim());
        if(!cells.every(x=>/^:?-{3,}:?$/.test(x))) rows.push(cells);
        i++;
      }
      out.push(tableXml(rows)); continue;
    }
    const h=line.match(/^(#{1,3})\s+(.*)$/);
    if(h){ flush(); out.push(para(h[2], h[1].length===1?'Title':h[1].length===2?'Heading1':'Heading2')); i++; continue; }
    if(line.startsWith('- ')){flush();out.push(listPara(line.slice(2),1));i++;continue;}
    const ol=line.match(/^\d+\.\s+(.*)$/);
    if(ol){flush();out.push(listPara(ol[1],2));i++;continue;}
    pbuf.push(line.trim());i++;
  }
  flush(); return out.join('');
}
const wordBody=parseMarkdown(article);
const section=`<w:sectPr><w:headerReference w:type="default" r:id="rId4"/><w:footerReference w:type="default" r:id="rId5"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/><w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>`;
const documentXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>${wordBody}${section}</w:body></w:document>`;
const stylesXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="0" w:after="220"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="36"/><w:color w:val="13233F"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="100"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="30"/><w:color w:val="13233F"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="180" w:after="80"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="26"/><w:color w:val="1E5A76"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="TableHeader"><w:name w:val="Table Header"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:sz w:val="18"/></w:rPr><w:pPr><w:spacing w:after="0" w:line="220"/></w:pPr></w:style><w:style w:type="paragraph" w:styleId="TableText"><w:name w:val="Table Text"/><w:basedOn w:val="Normal"/><w:rPr><w:sz w:val="18"/></w:rPr><w:pPr><w:spacing w:after="0" w:line="220"/></w:pPr></w:style><w:style w:type="paragraph" w:styleId="FootnoteText"><w:name w:val="footnote text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="40" w:line="220"/></w:pPr><w:rPr><w:sz w:val="18"/></w:rPr></w:style><w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="Footnote Reference"/><w:rPr><w:vertAlign w:val="superscript"/><w:sz w:val="18"/></w:rPr></w:style><w:style w:type="character" w:styleId="CodeChar"><w:name w:val="Code Char"/><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/><w:sz w:val="21"/></w:rPr></w:style></w:styles>`;
const numberingXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" w:pos="720"/></w:tabs><w:ind w:left="720" w:hanging="360"/></w:pPr><w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol"/></w:rPr></w:lvl></w:abstractNum><w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" w:pos="720"/></w:tabs><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num></w:numbering>`;
const footnoteXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote><w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>${Object.entries(notes).map(([id,text])=>`<w:footnote w:id="${id}"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/></w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteRef/></w:r><w:r><w:t xml:space="preserve"> ${esc(text)}</w:t></w:r></w:p></w:footnote>`).join('')}</w:footnotes>`;
const headerXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:pStyle w:val="Normal"/><w:jc w:val="right"/></w:pPr><w:r><w:rPr><w:color w:val="65758B"/><w:sz w:val="18"/></w:rPr><w:t>Research article draft</w:t></w:r></w:p></w:hdr>`;
const footerXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:color w:val="65758B"/><w:sz w:val="18"/></w:rPr><w:t>Page </w:t></w:r><w:fldSimple w:instr="PAGE"><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>`;
const docRels=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/><Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/><Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>`;
const docTypes=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/><Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/><Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>`;
const rootRels=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>`;
const settingsXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:zoom w:percent="100"/><w:defaultTabStop w:val="720"/><w:characterSpacingControl w:val="doNotCompress"/></w:settings>`;
const coreXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>Architecture Recommendations and Failure-Risk Analysis</dc:title><dc:subject>Research paper article</dc:subject><dc:creator>MSc Data Science Project</dc:creator><cp:keywords>software architecture, synthetic benchmark, failure risk</cp:keywords><dcterms:created xsi:type="dcterms:W3CDTF">2026-12-18T00:00:00Z</dcterms:created></cp:coreProperties>`;
const appXml=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>Open XML authoring script</Application><Pages>0</Pages><Words>0</Words><Company>MSc Data Science Project</Company></Properties>`;

// Slides are entirely native PowerPoint shapes; chart-like ranges are editable lines and markers.
const C={navy:'14243A',teal:'168C8C',blue:'3274A1',gold:'D59A33',red:'B42318',ink:'25354A',muted:'65758B',pale:'EEF3F7',light:'F5F8FB',white:'FFFFFF',line:'CFD8E3'};
const slides=[
 {type:'cover',title:'Architecture Recommendations and Failure-Risk Analysis',subtitle:'A multi-agent, data-driven study using a synthetic distributed-systems benchmark',source:'Research project article • 18 December 2026'},
 {type:'summary',title:'The benchmark shows a stable association, not production advice',source:'Source: main.ipynb, training-only adjusted comparison and secondary validation check.'},
 {type:'audit',title:'The supplied benchmark is complete but has important design limits',source:'Source: dataset audit, DATASETS.md, and main.ipynb.'},
 {type:'label',title:'The severe label cannot be treated as independently verified',source:'Source: full-CSV label audit in main.ipynb; user-provided data-card description.'},
 {type:'method',title:'The comparison used the same size and workload profiles',source:'Source: frozen split manifest and training-only protocol in main.ipynb.'},
 {type:'result',title:'Event-driven ranks lowest; hybrid ranks highest in every group',source:'Source: cross-fitted adjusted estimates in main.ipynb; unhealthy label, training split.'},
 {type:'validation',title:'Validation preserved the training rank in all 36 cells',source:'Source: frozen-model secondary validation check in main.ipynb.'},
 {type:'stability',title:'The ordering survives fold and support sensitivity checks',source:'Source: training-only stability analysis in main.ipynb; five fold seeds.'},
 {type:'risk',title:'The data do not support a meaningful failure-risk threshold',source:'Source: training structural and operational profiles; Phase 2 structural report.'},
 {type:'scope',title:'Use the ranking only as a synthetic benchmark hypothesis',source:'Source: analysis synthesis; size eligibility rule confirmed by the user.'},
 {type:'workflow',title:'The six-role workflow is deterministic, not a live LLM study',source:'Source: phase3 workflow report and project decision register.'},
];

function run(text,pt=18,color=C.ink,bold=false,align='l'){
 return `<a:p><a:pPr algn="${align}"/><a:r><a:rPr lang="en-US" sz="${Math.round(pt*100)}" b="${bold?1:0}"><a:solidFill><a:srgbClr val="${color}"/></a:solidFill><a:latin typeface="Arial"/></a:rPr><a:t xml:space="preserve">${esc(text)}</a:t></a:r><a:endParaRPr lang="en-US" sz="${Math.round(pt*100)}"/></a:p>`;
}
let shapeId=2;
function textShape(x,y,w,h,text,{pt=18,color=C.ink,bold=false,align='l',fill=null,margin=.08}={}){
 const id=shapeId++, paras=String(text).split('\n').map(s=>run(s,pt,color,bold,align)).join('');
 const fillXml=fill?`<a:solidFill><a:srgbClr val="${fill}"/></a:solidFill>`:'<a:noFill/>';
 return `<p:sp><p:nvSpPr><p:cNvPr id="${id}" name="Text ${id}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="${emu(x)}" y="${emu(y)}"/><a:ext cx="${emu(w)}" cy="${emu(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>${fillXml}<a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="${emu(margin)}" rIns="${emu(margin)}" tIns="${emu(margin)}" bIns="${emu(margin)}" anchor="t"><a:normAutofit/></a:bodyPr><a:lstStyle/>${paras}</p:txBody></p:sp>`;
}
function rect(x,y,w,h,fill,line=null){
 const id=shapeId++;
 return `<p:sp><p:nvSpPr><p:cNvPr id="${id}" name="Shape ${id}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="${emu(x)}" y="${emu(y)}"/><a:ext cx="${emu(w)}" cy="${emu(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="${fill}"/></a:solidFill>${line?`<a:ln w="12700"><a:solidFill><a:srgbClr val="${line}"/></a:solidFill></a:ln>`:'<a:ln><a:noFill/></a:ln>'}</p:spPr></p:sp>`;
}
function line(x1,y1,x2,y2,color=C.line,width=1.5){
 const id=shapeId++, dx=x2-x1,dy=y2-y1;
 return `<p:sp><p:nvSpPr><p:cNvPr id="${id}" name="Line ${id}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="${emu(x1)}" y="${emu(y1)}"/><a:ext cx="${emu(dx)}" cy="${emu(dy)}"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="${Math.round(width*12700)}"><a:solidFill><a:srgbClr val="${color}"/></a:solidFill><a:prstDash val="solid"/></a:ln></p:spPr></p:sp>`;
}
function dot(x,y,d,color){return rect(x-d/2,y-d/2,d,d,color);}
function slideFrame(index,slide){
 shapeId=2;
 let shapes='';
 const cover=slide.type==='cover';
 if(cover){
   shapes+=rect(0,0,13.333,7.5,C.navy);
   shapes+=rect(0,0,.18,7.5,C.teal);
   shapes+=textShape(.85,1.35,11.7,1.65,slide.title,{pt:31,color:C.white,bold:true,margin:0});
   shapes+=textShape(.9,3.2,11.1,1.05,slide.subtitle,{pt:20,color:'D9E6F2',margin:0});
   shapes+=rect(.9,4.62,1.1,.08,C.teal);
   shapes+=textShape(.9,6.55,11,.35,slide.source,{pt:11,color:'C6D2DF',margin:0});
   return makeSlideXml(shapes);
 }
 shapes+=rect(0,0,13.333,.12,C.teal);
 shapes+=textShape(.62,.35,12.0,.58,slide.title,{pt:25,color:C.navy,bold:true,margin:0});
 shapes+=line(.62,1.08,12.7,1.08,C.line,1);
 shapes+=buildSlideBody(slide);
 shapes+=line(.62,6.93,12.7,6.93,C.line,.7);
 if(['label','result','validation','stability','risk','scope'].includes(slide.type)){
   shapes+=textShape(.7,6.64,12.0,.22,'[DATA LIMITATION: synthetic snapshot labels; severe-label rule is unverified]',{pt:8.5,color:C.red,bold:true,margin:0});
 }
 shapes+=textShape(.7,7.02,11.8,.23,slide.source,{pt:8,color:C.muted,margin:0});
 shapes+=textShape(12.15,7.0,.45,.25,String(index),{pt:9,color:C.muted,align:'r',margin:0});
 return makeSlideXml(shapes);
}
function buildSlideBody(s){
 let z='';
 if(s.type==='summary'){
   z+=textShape(.85,1.45,6.2,1.25,'Among non-monolith systems (5–59 services), the adjusted unhealthy-label ordering was consistent across size bands and deployments.',{pt:22,color:C.ink,bold:true});
   z+=textShape(.85,3.05,5.8,2.1,'Event-driven: lowest estimated rates\nServerless: next lowest\nMicroservices: higher\nHybrid: highest\n\nThis is a synthetic benchmark association, not causal or production guidance.',{pt:17,color:C.ink});
   z+=rect(7.15,1.65,4.75,3.65,C.pale);
   z+=textShape(7.5,2.0,4.1,.7,'36 / 36',{pt:38,color:C.teal,bold:true,align:'ctr'});
   z+=textShape(7.5,2.8,4.1,1.1,'validation cells preserved the training architecture rank',{pt:18,color:C.navy,bold:true,align:'ctr'});
   z+=textShape(7.4,4.2,4.3,.75,'Severe-label analyses remain exploratory.',{pt:15,color:C.red,bold:true,align:'ctr'});
 } else if(s.type==='audit'){
   const cards=[['200,000','rows'],['21','columns'],['0','missing cells'],['0','exact duplicate rows']];
   cards.forEach((c,i)=>{const x=.75+i*3.1;z+=rect(x,1.45,2.65,1.2,C.pale);z+=textShape(x+.1,1.6,2.45,.52,c[0],{pt:27,color:C.teal,bold:true,align:'ctr'});z+=textShape(x+.1,2.13,2.45,.3,c[1],{pt:13,color:C.ink,align:'ctr'});});
   z+=textShape(.9,3.15,5.1,2.25,'Architecture size support\nMonolith: 1–4 services\nOther architectures: 5–59 services\nNo cross-architecture size overlap for monoliths.',{pt:19,color:C.ink});
   z+=textShape(6.1,3.15,5.8,2.1,'Missing system/run IDs and timestamps\nRow independence cannot be checked\nTemporal prediction cannot be assessed\nProvenance and CC BY-SA 4.0 terms were reported by the user.',{pt:18,color:C.ink});
   z+=textShape(.9,5.55,11.3,.55,'SHA-256: 5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992',{pt:11,color:C.muted});
 } else if(s.type==='label'){
   z+=rect(.85,1.55,5.2,3.55,'FCEBE9');
   z+=textShape(1.15,1.9,4.7,.7,'1,253 / 1,253',{pt:30,color:C.red,bold:true,align:'ctr'});
   z+=textShape(1.2,2.75,4.6,1.35,'severe rows have error rate above 15%; none of the 198,747 other rows do',{pt:18,color:C.ink,align:'ctr'});
   z+=textShape(6.6,1.55,5.4,3.8,'The data card omits the label rule.\nThe generator code is unavailable.\n\nTherefore: severe-label models are exploratory only.\n\nThe 15% separator is not a validated alert threshold.',{pt:18,color:C.ink});
 } else if(s.type==='method'){
   z+=textShape(.9,1.45,5.25,3.9,'Frozen row split\nTrain: 119,990\nValidation: 39,991\nTest: 40,019 (evaluated once)\n\nNew model fitting: training only\nValidation: secondary consistency check, no tuning\nTest: no new analysis',{pt:18,color:C.ink});
   z+=textShape(6.55,1.45,5.3,4.0,'Features\nArchitecture × service-size band\nDeployment type\nRequests/sec, payload, read/write ratio, peak multiplier\n\nExcluded\nError rate, CPU, latency, flags, state, root cause',{pt:17,color:C.ink});
 } else if(s.type==='result'){
   const vals=[['Event-driven',.503,.514,C.teal],['Serverless',.575,.591,C.blue],['Microservices',.640,.654,C.gold],['Hybrid',.708,.723,C.red]];
   const x0=4.5,x1=11.9,lo=.45,hi=.75;
   z+=textShape(.9,1.35,11.3,.45,'Cross-fitted adjusted unhealthy-label estimates; each candidate scored on the same training profiles.',{pt:15,color:C.muted});
   vals.forEach((v,i)=>{
     const y=2.1+i*.82, a=x0+(v[1]-lo)/(hi-lo)*(x1-x0), b=x0+(v[2]-lo)/(hi-lo)*(x1-x0);
     z+=textShape(.95,y-.15,3.1,.4,v[0],{pt:17,color:C.ink,bold:true,margin:0});
     z+=line(a,y,b,y,v[3],5); z+=dot((a+b)/2,y,.17,v[3]);
     z+=textShape(10.0,y-.17,2.3,.4,`${(v[1]*100).toFixed(1)}–${(v[2]*100).toFixed(1)}%`,{pt:15,color:C.ink,margin:0});
   });
   z+=line(x0,5.6,x1,5.6,C.muted,1);
   [.45,.50,.55,.60,.65,.70,.75].forEach(t=>{const x=x0+(t-lo)/(hi-lo)*(x1-x0);z+=line(x,5.52,x,5.68,C.muted,.8);z+=textShape(x-.25,5.75,.55,.25,`${Math.round(t*100)}%`,{pt:9,color:C.muted,align:'ctr',margin:0});});
 } else if(s.type==='validation'){
   z+=rect(.9,1.55,3.1,2.0,C.pale);z+=textShape(1.05,1.8,2.8,.7,'36 / 36',{pt:36,color:C.teal,bold:true,align:'ctr'});z+=textShape(1.1,2.6,2.7,.6,'rank matches',{pt:17,color:C.ink,align:'ctr'});
   z+=rect(4.35,1.55,3.1,2.0,C.pale);z+=textShape(4.5,1.8,2.8,.7,'20,844',{pt:30,color:C.blue,bold:true,align:'ctr'});z+=textShape(4.55,2.6,2.7,.6,'validation profiles',{pt:16,color:C.ink,align:'ctr'});
   z+=rect(7.8,1.55,4.0,2.0,C.pale);z+=textShape(8.0,1.8,3.6,.7,'0.767',{pt:32,color:C.gold,bold:true,align:'ctr'});z+=textShape(8.1,2.6,3.4,.6,'average precision',{pt:16,color:C.ink,align:'ctr'});
   z+=textShape(.95,4.15,10.8,1.2,'Validation was used earlier for model selection, so this is a secondary consistency check, not independent confirmation. No tuning followed.',{pt:18,color:C.ink});
 } else if(s.type==='stability'){
   z+=rect(.9,1.55,5.0,2.2,C.pale);z+=textShape(1.2,1.8,4.4,.7,'62,858 profiles',{pt:28,color:C.teal,bold:true,align:'ctr'});z+=textShape(1.2,2.65,4.4,.5,'central 90% workload support',{pt:17,color:C.ink,align:'ctr'});
   z+=rect(6.4,1.55,5.0,2.2,C.pale);z+=textShape(6.7,1.8,4.4,.7,'38,921 profiles',{pt:28,color:C.blue,bold:true,align:'ctr'});z+=textShape(6.7,2.65,4.4,.5,'central 80% workload support',{pt:17,color:C.ink,align:'ctr'});
   z+=textShape(1.0,4.15,11.1,1.25,'Five fold seeds × two support widths\nEvent-driven lowest and hybrid highest in all 18 deployment/size/support groups.',{pt:19,color:C.ink,bold:true});
   z+=textShape(1.0,5.75,11.0,.45,'Fold-seed ranges show sensitivity, not confidence intervals or independent replication.',{pt:13,color:C.muted});
 } else if(s.type==='risk'){
   z+=rect(.95,1.5,3.3,2.0,'FCEBE9');z+=textShape(1.1,1.82,3.0,.65,'0.10%',{pt:34,color:C.red,bold:true,align:'ctr'});z+=textShape(1.15,2.6,2.9,.55,'pool exhaustion\n120 / 119,990 training rows',{pt:14,color:C.ink,align:'ctr'});
   z+=textShape(4.8,1.5,7.1,2.0,'Database/service rates are non-monotonic.\nCommunication-type rates are close.\n\nNo meaningful threshold is supported.',{pt:20,color:C.ink,bold:true});
   z+=textShape(1.0,4.15,10.9,1.3,'Severe label validity is unresolved. Operational flags and root-cause categories are contemporaneous generated fields, not independent causal evidence.',{pt:18,color:C.ink});
 } else if(s.type==='scope'){
   z+=textShape(.95,1.45,11.2,4.9,'Supported statement\nIn this synthetic benchmark and shared support, event-driven has lower estimated unhealthy-label rates; hybrid has higher rates.\n\nAbstain\nDo not rank monolith against alternatives at 1–4 services: no comparator exists.\nDo not give production architecture advice from these data.\nDo not claim severe-risk prediction or a 15% threshold.\nDo not claim a structural/operational threshold or causal effect.',{pt:18,color:C.ink});
 } else if(s.type==='workflow'){
   z+=textShape(.9,1.45,5.2,3.9,'Implemented\nSix deterministic evidence-bound roles\nAllowlisted evidence IDs\nHashes and bounded calls\nOffline workflow checks passed earlier',{pt:18,color:C.ink});
   z+=textShape(6.5,1.45,5.3,3.9,'Not evaluated\nLive LLM multi-agent comparison\nSingle-agent baseline comparison\nIndependent production-data replication\n\nNext evidence needed: verified generator/labels or an independent dataset.',{pt:18,color:C.ink});
 }
 return z;
}
function makeSlideXml(shapes){
 return `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>${shapes}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>`;
}
const slideMaster=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMap accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" bg1="lt1" bg2="lt2" tx1="dk1" tx2="dk2" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle><a:lvl1pPr algn="l"><a:defRPr sz="2800" b="1"/></a:lvl1pPr></p:titleStyle><p:bodyStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:bodyStyle><p:otherStyle><a:defPPr><a:defRPr sz="1400"/></a:defPPr></p:otherStyle></p:txStyles></p:sldMaster>`;
const slideLayout=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1"><p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>`;
const theme=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Research"><a:themeElements><a:clrScheme name="Research"><a:dk1><a:srgbClr val="14243A"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="25354A"/></a:dk2><a:lt2><a:srgbClr val="EEF3F7"/></a:lt2><a:accent1><a:srgbClr val="168C8C"/></a:accent1><a:accent2><a:srgbClr val="3274A1"/></a:accent2><a:accent3><a:srgbClr val="D59A33"/></a:accent3><a:accent4><a:srgbClr val="B42318"/></a:accent4><a:accent5><a:srgbClr val="8495A8"/></a:accent5><a:accent6><a:srgbClr val="68A7A7"/></a:accent6><a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink></a:clrScheme><a:fontScheme name="Arial"><a:majorFont><a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/></a:majorFont><a:minorFont><a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/></a:minorFont></a:fontScheme><a:fmtScheme name="Research"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="lt1"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>`;

async function writeDocx(){
 const stage=await fs.mkdtemp(path.join(os.tmpdir(),'research-docx-'));
 const files={
  '[Content_Types].xml':docTypes,
  '_rels/.rels':rootRels,
  'word/document.xml':documentXml,
  'word/styles.xml':stylesXml,
  'word/numbering.xml':numberingXml,
  'word/footnotes.xml':footnoteXml,
  'word/header1.xml':headerXml,
  'word/footer1.xml':footerXml,
  'word/_rels/document.xml.rels':docRels,
  'word/settings.xml':settingsXml,
  'docProps/core.xml':coreXml,
  'docProps/app.xml':appXml,
 };
 for(const [name,data] of Object.entries(files)){const full=path.join(stage,name);await fs.mkdir(path.dirname(full),{recursive:true});await fs.writeFile(full,data);}
 const out=path.join(resultsDir,'research_paper.docx');
 await fs.rm(out,{force:true});
 execFileSync('zip',['-q','-r',out,'.'],{cwd:stage});
 await fs.rm(stage,{recursive:true,force:true});
}

function htmlDeck(){
 const body=slides.map((s,i)=>`<section class="slide ${s.type==='cover'?'cover':''}" id="slide-${i+1}"><div class="top"></div><h1>${esc(s.title)}</h1>${buildHtmlBody(s)}<footer><span>${esc(s.source)}</span><b>${i+1}</b></footer></section>`).join('');
 return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Research presentation</title><style>*{box-sizing:border-box}body{margin:0;background:#dfe6ec;color:#25354a;font-family:Arial,sans-serif}.slide{position:relative;width:min(1280px,96vw);aspect-ratio:16/9;margin:20px auto;background:white;padding:42px 64px 56px;box-shadow:0 8px 24px #14243a22;display:none;overflow:hidden}.slide.active{display:block}.slide.cover{background:#14243a;color:#fff;padding-top:145px}.top{position:absolute;left:0;top:0;width:100%;height:12px;background:#168c8c}.cover .top{height:100%;width:15px}.slide h1{font-size:34px;line-height:1.12;color:#14243a;margin:0 0 30px;border-bottom:1px solid #cfd8e3;padding-bottom:18px}.cover h1{color:white;border:0;font-size:52px;max-width:1050px}.subtitle{font-size:24px;color:#d9e6f2;max-width:1000px}.body{font-size:22px;line-height:1.4;white-space:pre-line}.metric{font-size:50px;color:#168c8c;font-weight:700}.red{color:#b42318;font-weight:bold}.source{position:absolute;left:64px;right:90px;bottom:16px;color:#65758b;font-size:12px;border-top:1px solid #cfd8e3;padding-top:10px}.nav{position:fixed;right:16px;bottom:16px;display:flex;gap:8px}.nav button{padding:10px 14px;border:0;background:#14243a;color:white;border-radius:4px;font-size:16px}.range{font-size:24px;font-weight:700;color:#168c8c;margin:30px 0}.cards{display:flex;gap:18px;margin:28px 0}.card{background:#eef3f7;padding:24px;flex:1;text-align:center;font-size:18px}.card strong{display:block;font-size:34px;color:#168c8c;margin-bottom:8px}.limit{color:#b42318;font-weight:bold;margin-top:22px}</style></head><body>${body}<div class="nav"><button id="prev">Previous</button><button id="next">Next</button></div><script>let i=0;const s=[...document.querySelectorAll('.slide')];function show(n){i=(n+s.length)%s.length;s.forEach((x,j)=>x.classList.toggle('active',j===i))}show(0);document.getElementById('prev').onclick=()=>show(i-1);document.getElementById('next').onclick=()=>show(i+1);document.addEventListener('keydown',e=>{if(e.key==='ArrowRight'||e.key===' '){show(i+1)}if(e.key==='ArrowLeft'){show(i-1)}})</script></body></html>`;
}
function buildHtmlBody(s){
 if(s.type==='cover') return `<p class="subtitle">${esc(s.subtitle)}</p><p class="source">${esc(s.source)}</p>`;
 if(s.type==='result') return `<p class="body">Cross-fitted standardized unhealthy-label estimates across deployment and size cells:</p><div class="range">Event-driven 50.3–51.4%　 Serverless 57.5–59.1%　 Microservices 64.0–65.4%　 Hybrid 70.8–72.3%</div><p class="limit">[DATA LIMITATION: synthetic snapshot labels; severe-label rule is unverified]</p>`;
 if(s.type==='validation') return `<div class="cards"><div class="card"><strong>36 / 36</strong>rank matches</div><div class="card"><strong>20,844</strong>validation profiles</div><div class="card"><strong>0.767</strong>average precision</div></div><p class="body">Validation had informed earlier project model choices, so this is a secondary consistency check rather than independent confirmation.</p><p class="limit">[DATA LIMITATION: validation is not a new independent test]</p>`;
 const bodies={
  summary:'The adjusted unhealthy-label ordering was consistent across non-monolith sizes and deployments. Event-driven had the lowest estimated rate; hybrid had the highest. This is a synthetic benchmark association, not production guidance.',
  audit:'200,000 rows • 21 columns • 0 missing cells • 0 exact duplicate rows. Monolith: 1–4 services. Other architectures: 5–59 services. No timestamp or system/run ID is available.',
  label:'All 1,253 severe rows have error_rate_percent > 15; none of the other 198,747 rows do. The data card omits the label rule and generator code is unavailable. Severe-label analyses remain exploratory; 15% is not an operational threshold.',
  method:'Training: 119,990 • Validation: 39,991 • Test: 40,019 (evaluated once). New fitting uses training data; validation is a secondary check; no new test evaluation. Only pre-deployment workload and design variables enter the adjusted model.',
  stability:'Five fold seeds × two support widths. Central 90%: 62,858 profiles. Central 80%: 38,921 profiles. Event-driven lowest and hybrid highest in all 18 groups. Fold ranges are not confidence intervals.',
  risk:'Connection-pool exhaustion: 120 / 119,990 training rows (0.10%). Rates by database and service count are non-monotonic. No meaningful structural or operational threshold is supported.',
  scope:'Conditional synthetic-data association only. Abstain for monolith comparisons at 1–4 services; no comparator exists. No production, causal, future-prediction, or severe-risk claim is supported.',
  workflow:'The six-role workflow is deterministic and evidence-bound. Live LLM multi-agent comparison was not evaluated. Independent data or verified generator/label code is needed for stronger recommendations.'
 };
 const limit=['label','result','validation','stability','risk','scope'].includes(s.type)?'<p class="limit">[DATA LIMITATION: synthetic snapshots; severe-label rule unverified]</p>':'';
 return `<p class="body">${esc(bodies[s.type]||'')}</p>${limit}`;
}

async function writePptx(){
 const stage=await fs.mkdtemp(path.join(os.tmpdir(),'research-pptx-'));
 const rel=path.join(stage,'ppt/_rels'); await fs.mkdir(rel,{recursive:true});
 const slideIds=slides.map((_,i)=>`<p:sldId id="${256+i}" r:id="rId${i+2}"/>`).join('');
 const pRels=[`<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>`,...slides.map((_,i)=>`<Relationship Id="rId${i+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide${i+1}.xml"/>`)].join('');
 const pres=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>${slideIds}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000" type="wide"/><p:notesSz cx="6858000" cy="9144000"/><p:defaultTextStyle><a:defPPr><a:defRPr lang="en-US"/></a:defPPr></p:defaultTextStyle></p:presentation>`;
 const types=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/><Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>${slides.map((_,i)=>`<Override PartName="/ppt/slides/slide${i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>`).join('')}<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>`;
 const relRoot=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>`;
 const presRel=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${pRels}</Relationships>`;
 const relSlideLayout=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/></Relationships>`;
 const relLayoutMaster=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/></Relationships>`;
 const relMaster=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/></Relationships>`;
 const core=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Architecture Recommendations and Failure-Risk Analysis</dc:title><dc:creator>MSc Data Science Project</dc:creator><dc:subject>Research presentation</dc:subject></cp:coreProperties>`;
 const app=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>Open XML authoring script</Application><Slides>${slides.length}</Slides><Company>MSc Data Science Project</Company></Properties>`;
 const files={
  '[Content_Types].xml':types,'_rels/.rels':relRoot,
  'ppt/presentation.xml':pres,'ppt/_rels/presentation.xml.rels':presRel,
  'ppt/slideMasters/slideMaster1.xml':slideMaster,'ppt/slideMasters/_rels/slideMaster1.xml.rels':relMaster,
  'ppt/slideLayouts/slideLayout1.xml':slideLayout,'ppt/slideLayouts/_rels/slideLayout1.xml.rels':relLayoutMaster,
  'ppt/theme/theme1.xml':theme,'docProps/core.xml':core,'docProps/app.xml':app,
 };
 slides.forEach((s,i)=>{
  files[`ppt/slides/slide${i+1}.xml`]=slideFrame(i+1,s);
  files[`ppt/slides/_rels/slide${i+1}.xml.rels`]=relSlideLayout;
 });
 for(const [name,data] of Object.entries(files)){const full=path.join(stage,name);await fs.mkdir(path.dirname(full),{recursive:true});await fs.writeFile(full,data);}
 const out=path.join(resultsDir,'research_presentation.pptx');await fs.rm(out,{force:true});execFileSync('zip',['-q','-r',out,'.'],{cwd:stage});await fs.rm(stage,{recursive:true,force:true});
 await fs.writeFile(path.join(resultsDir,'presentation.html'),htmlDeck());
}
await writeDocx();
await writePptx();
console.log('Created results/research_paper.docx and results/research_presentation.pptx; updated results/presentation.html');
