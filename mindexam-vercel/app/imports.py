"""Excel templates and row validation for platform imports."""
import base64
from io import BytesIO
from zipfile import ZipFile

HEADERS = {'机构':['机构名称','状态'],'学生':['姓名','手机号','所属机构'],'大纲':['一级分类','二级分类','三级分类','四级分类','五级分类'],'题目':['题型','题干','选项一','选项二','选项三','正确答案','关联大纲','分类路径','答案解析']}

def excel():
    try:
        import openpyxl
        return openpyxl
    except ImportError:
        raise ValueError('请先安装 requirements.txt 中的 Excel 依赖')

def template(kind,orgs,outlines):
    from openpyxl.worksheet.datavalidation import DataValidation
    book=excel().Workbook()
    sheet=book.active
    sheet.title='导入数据'
    sheet.append(HEADERS[kind])
    if kind=='大纲':
        sheet.append(['此模板为最高层级示例，请根据大纲层级删除列；请在导入前删除本说明行及示例数据'])
        sheet.merge_cells('A2:E2')
        for i in range(4):
            sheet.append(['一级分类001','二级分类00'+str(1+i//2),'三级分类00'+str(1+i//2),'四级分类00'+str(i+1),'五级分类00'+str(i+1)])
        for span in ['A3:A6','B3:B4','B5:B6','C3:C4','C5:C6']:sheet.merge_cells(span)
    if kind=='学生':
        sheet.append(['一行一名考生；手机号为考生登录账号；「所属机构」列为下拉选择；请在导入前删除本说明行及示例数据'])
        for i in range(2):
            sheet.append([f'姓名示例00{i+1}',f'1370000000{i+1}',orgs[i%len(orgs)] if orgs else ''])
    if kind=='机构':
        sheet.append(['一行一个机构；状态留空默认启用；请在导入前删除本说明行及示例数据'])
        sheet.append(['机构名称001','启用'])
        sheet.append(['机构名称002','停用'])
    sheet.freeze_panes='A2'
    source=book.create_sheet('选项来源')
    source.sheet_state='hidden'
    def dropdown(column,values,source_col):
        if not values:return
        for row,value in enumerate(values,1):source[f'{source_col}{row}']=value
        rule=DataValidation(type='list',formula1=f"'{source.title}'!${source_col}$1:${source_col}${len(values)}",showErrorMessage=True)
        sheet.add_data_validation(rule)
        rule.add(f'{column}2:{column}5001')
    if kind=='机构':dropdown('B',['启用','停用'],'A')
    if kind=='学生':dropdown('C',orgs,'A')
    if kind=='题目':
        question_dropdowns(book,sheet,source,outlines)
        sheet.append(['一行一道题；请在导入前删除本说明行及示例数据。选项列可追加，判断题选项留空。'])
        sheet.merge_cells('A2:I2')
        example='002 精神科规范化培训考核大纲'
        for number,typ,opts,answer,outline,path in [
            ('001','单选',['选项一','选项二',''],'2',example,'一级名称001/二级名称001/三级名称001'),
            ('002','多选',['选项一','选项二','选项三'],'1,3',example,'一级名称001/二级名称001/三级名称002'),
            ('003','判断',['','',''],'正确','004 护理三基培训考核大纲','基础护理/无菌操作')]:
            sheet.append([typ,'题干示例'+number,*opts,answer,outline,path,'答案解析示例'+number])
    for cell in sheet[1]:sheet.column_dimensions[cell.column_letter].width=22
    buf=BytesIO();book.save(buf)
    return base64.b64encode(buf.getvalue()).decode()

def rows(kind,encoded):
    raw=BytesIO(base64.b64decode(encoded,validate=True))
    with ZipFile(raw) as archive:
        if sum(i.file_size for i in archive.infolist())>12_000_000:raise ValueError('文件过大')
    raw.seek(0)
    book=excel().load_workbook(raw,read_only=True,data_only=True)
    try:
        sheet=book.worksheets[0]
        if sheet.max_row>5001 or sheet.max_column>64:raise ValueError('最多导入 5000 行、64 列')
        it=sheet.values
        header=list(next(it,[]))
        if not set(HEADERS[kind])<=set(header):raise ValueError('表头与模板不匹配')
        for line,values in enumerate(it,2):
            row={key:str(v).strip() if v is not None else '' for key,v in zip(header,values)}
            if not any(row.values()):continue
            if kind=='机构':
                if row['状态'] not in ('启用','停用'):raise ValueError('机构状态无效')
                data=dict(name=row['机构名称'],enabled=row['状态']=='启用')
            elif kind=='学生':data=dict(name=row['姓名'],phone=row['手机号'],org=row['所属机构'])
            else:
                opts=[row[h] for h in header if isinstance(h,str) and h.startswith('选项') and row[h]]
                answer=row['正确答案']
                if row['题型']=='判断' and answer in ['正确','错误']:
                    opts=['正确','错误'];answer=str(opts.index(answer)+1)
                data=dict(name=row['题干'],type=row['题型'],options=opts,right=[int(x.strip())-1 for x in answer.replace('，',',').split(',')],analysis=row['答案解析'],outline=row['关联大纲'],category=row['分类路径'])
            yield line,data
    finally:book.close()

def outline_file(filename, encoded):
    """One file represents one draft. Blank ancestor cells continue the preceding branch."""
    import csv
    from pathlib import Path
    from io import StringIO
    file=Path(filename)
    name=file.stem.strip()
    if not 0<len(name)<=30:raise ValueError('文件名须为 1–30 字的大纲名称')
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)>5*1024*1024:raise ValueError('文件超过 5MB')
    suffix=file.suffix.lower()
    if suffix=='.csv':
        try:text=raw.decode('utf-8-sig')
        except UnicodeDecodeError:text=raw.decode('gb18030')
        values=csv.reader(StringIO(text))
    elif suffix=='.xlsx':
        with ZipFile(BytesIO(raw)) as archive:
            if sum(i.file_size for i in archive.infolist())>32_000_000:raise ValueError('解压后的文件过大')
        book=excel().load_workbook(BytesIO(raw),read_only=True,data_only=True)
        try:
            sheet=book.worksheets[0]
            if sheet.max_row>5001 or sheet.max_column>16:raise ValueError('模板行数或列数超限')
            values=iter(list(sheet.values))
        finally:book.close()
    elif suffix=='.xls':
        import xlrd
        try:book=xlrd.open_workbook(file_contents=raw,on_demand=True)
        except xlrd.XLRDError as err:raise ValueError('xls 文件无效') from err
        try:
            sheet=book.sheet_by_index(0)
            if sheet.nrows>5001 or sheet.ncols>16:raise ValueError('模板行数或列数超限')
            values=iter([sheet.row_values(i) for i in range(sheet.nrows)])
        finally:book.release_resources()
    else:raise ValueError('请选择 xlsx、xls 或 csv 文件')
    header=list(next(values,[]))
    while header and not header[-1]:header.pop()
    if not header or header!=HEADERS['大纲'][:len(header)]:raise ValueError('表头须按一级至五级分类顺序填写')
    previous=[];tree=[];count=0;uid=0;depth=0
    for line,values_row in enumerate(values,2):
        if line>5001:raise ValueError('最多导入 5000 行')
        cells=[str(v).strip() if v is not None else '' for v in values_row]
        while cells and not cells[-1]:cells.pop()
        if not cells:continue
        if len(cells)>len(header):raise ValueError(f'第 {line} 行超出模板层级')
        branch=[];nodes=tree
        for i,title in enumerate(cells):
            if not title and previous[:i]==branch and i<len(previous):title=previous[i]
            if not title or len(title)>30:raise ValueError(f'第 {line} 行第 {i+1} 级分类缺失或过长')
            branch.append(title)
            node=next((n for n in nodes if n['name']==title),None)
            if not node:
                uid+=1;node={'name':title,'id':uid,'children':[]};nodes.append(node)
            nodes=node['children']
        previous=branch;count+=1;depth=max(depth,len(branch))
    if not tree:raise ValueError('文件未包含分类数据')
    return dict(name=name,level=depth,tree=tree,draft=True),count

OPTION_COLUMNS = ['选项'+n for n in '一二三四五六七八九十']

def question_dropdowns(book, sheet, source, outlines):
    from openpyxl.utils import get_column_letter
    from openpyxl.workbook.defined_name import DefinedName
    from openpyxl.worksheet.datavalidation import DataValidation
    source.title='大纲列表'
    active=[o for o in outlines if not o.get('draft') and o.get('enabled',True)]
    def named(name, col, values):
        for i,value in enumerate(values,1):
            cell=source.cell(i,col,value)
            cell.data_type='s'
        letter=get_column_letter(col)
        ref=f"'{source.title}'!${letter}$1:${letter}${max(1,len(values))}"
        book.defined_names.add(DefinedName(name,attr_text=ref))
    named('OutlineNames',1,[o['name'] for o in active])
    named('AllPaths',2,sorted({p for o in active for p in o.get('items',[])}))
    for i,o in enumerate(active,1):
        named('Paths_'+str(i),i+2,o.get('items',[]))
    for col,formula in [('A','"单选,多选,判断"'),('G','OutlineNames'),('H','INDIRECT(IF($G2="","AllPaths","Paths_"&MATCH(SUBSTITUTE(SUBSTITUTE(SUBSTITUTE($G2,"~","~~"),"*","~*"),"?","~?"),OutlineNames,0)))')]:
        rule=DataValidation(type='list',formula1=formula,showErrorMessage=True)
        sheet.add_data_validation(rule)
        rule.add(f'{col}2:{col}5001')

def workbook_values(encoded,filename):
    from pathlib import Path
    import csv
    from io import StringIO
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)>5*1024*1024:raise ValueError('文件超过 5 MB')
    suffix=Path(filename).suffix.lower()
    if suffix=='.csv':
        try:text=raw.decode('utf-8-sig')
        except UnicodeDecodeError:text=raw.decode('gb18030')
        try:yield from csv.reader(StringIO(text,newline=''),strict=True)
        except csv.Error as err:raise ValueError('CSV 格式错误：'+str(err))
        return
    if suffix=='.xls':
        import xlrd
        try:book=xlrd.open_workbook(file_contents=raw,on_demand=True)
        except xlrd.XLRDError as err:raise ValueError('xls 文件无效') from err
        try:
            sheet=book.sheet_by_index(0)
            for i in range(sheet.nrows):
                yield [int(v) if isinstance(v,float) and v.is_integer() else v for v in sheet.row_values(i)]
        finally:book.release_resources()
        return
    if suffix!='.xlsx':raise ValueError('请选择 .xlsx、.xls 或 .csv 文件')
    with ZipFile(BytesIO(raw)) as archive:
        if sum(item.file_size for item in archive.infolist())>32_000_000:raise ValueError('解压后的工作簿过大')
    book=excel().load_workbook(BytesIO(raw),read_only=True,data_only=False)
    try:
        sheet=book.worksheets[0]
        sheet.reset_dimensions()
        yield from sheet.values
    finally:book.close()

def question_rows(encoded,filename='题库.xlsx'):
    from contextlib import closing
    with closing(workbook_values(encoded,filename)) as it:
        header=[str(h or '').strip() for h in next(it,())]
        required={'题型','题干','正确答案','关联大纲','分类路径'}
        if not required.issubset(header) or len(set(filter(None,header)))!=len(list(filter(None,header))):
            raise ValueError('模板缺少必填列或列名重复，请重新下载模板')
        for line,values in enumerate(it,2):
            if line>5001:raise ValueError('最多导入 5000 行')
            row={k:'' for k in header if k}
            row.update({k:str(v).strip() if v is not None else '' for k,v in zip(header,values) if k})
            if not any(row.values()):continue
            try:
                typ=row['题型'];ans=row['正确答案']
                opts=[row.get(k,'') for k in OPTION_COLUMNS]
                while opts and not opts[-1]:opts.pop()
                if typ=='判断':
                    if opts or ans not in ('正确','错误'):raise ValueError('判断题选项应留空，答案填写正确或错误')
                    opts=['正确','错误'];right=[opts.index(ans)]
                else:
                    if '' in opts:raise ValueError('选项须从选项一起连续填写')
                    try:right=[int(s.strip())-1 for s in ans.replace('，',',').split(',')]
                    except ValueError:raise ValueError('正确答案须填写选项序号，多选用逗号分隔')
                    if not all(0<=n<len(opts) for n in right):raise ValueError('正确答案序号超出选项范围')
                links=[]
                for key in header:
                    if not key.startswith('关联大纲'):continue
                    suffix=key[4:]
                    outline=row.get(key,'');path=row.get('分类路径'+suffix,'')
                    if suffix and not outline and not path:continue
                    if not outline or not path:raise ValueError('请填写关联大纲及对应分类路径')
                    links.append(dict(outline=outline,category=path))
                if any(len(key)!=64 or any(c not in '0123456789abcdef' for c in key) for key in filter(None,row.get('配图引用','').split(','))):
                    raise ValueError('配图引用无效')
                state=row.get('状态') or '启用'
                if state not in ('启用','停用'):raise ValueError('状态应为启用或停用')
                item=dict(name=row['题干'],type=typ,options=opts,right=right,links=links,analysis=row.get('答案解析',''),
                          enabled=state=='启用',images=list(filter(None,row.get('配图引用','').split(','))))
                yield line,item,''
            except ValueError as err:
                yield line,None,str(err)

def directory_rows(kind,encoded,filename):
    from contextlib import closing
    with closing(workbook_values(encoded,filename)) as values:
        headers=[str(v or '').strip() for v in next(values,())]
        if not set(HEADERS[kind]).issubset(headers):raise ValueError('表头与模板不匹配')
        for line,cells in enumerate(values,2):
            if line>5001:raise ValueError('最多导入 5000 行')
            row=dict(zip(headers,[str(v).strip() if v is not None else '' for v in cells]))
            if not any(row.values()):continue
            if kind=='机构':
                status=row.get('状态') or '启用'
                yield line,dict(name=row.get('机构名称',''),enabled=status=='启用'),('状态须为启用或停用' if status not in ('启用','停用') else '')
            else:
                name=row.get('姓名','')
                yield line,dict(name=name,phone=row.get('手机号',''),org=row.get('所属机构','')),('姓名须为1–20字' if not 0<len(name)<=20 else '')
