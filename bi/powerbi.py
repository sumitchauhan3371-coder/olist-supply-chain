"""Power BI project with a portable import model and native PBIR visuals."""
import base64
import json
from textwrap import wrap
from uuid import uuid5, NAMESPACE_URL

SCHEMA = 'https://developer.microsoft.com/json-schemas/fabric/'
INK, PURPLE, TEAL, MUTE = '#17213C', '#215BD8', '#E87430', '#53617B'
PCT, INT = '0.0%', '#,0'
DAX = {
    'Units ordered': ('CALCULATE(SUM(Operations[UnitsN]), Operations[Age] <= 12)',INT),
    'Forecast': ('CALCULATE(SUM(Operations[ForecastN]), Operations[Age] <= 12)','#,##0.0'),
    'WAPE': ('DIVIDE(SUM(Operations[ErrorN]),[Units ordered])',PCT),
    'Prior week WAPE': ('DIVIDE(SUM(Operations[NaiveErrorN]),[Units ordered])',PCT),
    'Stock': ('CALCULATE(SUM(Operations[StockN]), Operations[Age] = 1)',INT),
    'Order now': ('CALCULATE(SUM(Operations[OrderN]), Operations[Age] = 1)',INT),
    'Savings BRL': ('CALCULATE(SUM(Operations[SavingN]), Operations[Age] = 1)','#,##0.00'),
    'Delivered': ('CALCULATE(SUM(Operations[OrdersN]), Operations[Age] = 13)',INT),
    'Late arrivals': ('CALCULATE(SUM(Operations[LateN]), Operations[Age] = 13)',INT),
    'Late share': ('DIVIDE([Late arrivals],[Delivered])',PCT),
    'Average days': ('DIVIDE(SUM(Operations[DaysN]),[Delivered])','0.0'),
    'Reviewed': ('CALCULATE(SUM(Operations[ReviewedN]), Operations[Age] = 13)',INT),
    'Delays found': ('CALCULATE(SUM(Operations[FoundN]), Operations[Age] = 13)',INT),
    'Recall': ('DIVIDE([Delays found],[Late arrivals])',PCT),
    'Precision': ('DIVIDE([Delays found],[Reviewed])',PCT)
}


def save(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(doc, indent=2, ensure_ascii=False)+'\n').encode())


def identity(label):
    return str(uuid5(NAMESPACE_URL, 'relay/bi/'+label))


def schema(name, v='1.0.0'):
    return {'$schema': SCHEMA+'item/report/definition/'+name+'/'+v+'/schema.json'}


def model_file(data, types):
    # Base64 keeps arbitrary CSV punctuation out of the Power Query program.
    # Small chunks are used for compatibility with desktop text literal limits.
    parts = wrap(base64.b64encode(data).decode('ascii'), 8000)
    conversions = {'int64':'Int64.Type','string':'type text','double':'type number'}
    mtypes = ', '.join('{"'+k+'", '+conversions[v]+'}' for k,v in types.items())
    expr = ['let', '    Encoded = Text.Combine({'+', '.join('"'+s+'"' for s in parts)+'}),',
            '    Raw = Binary.FromText(Encoded, BinaryEncoding.Base64),',
            '    Source = Csv.Document(Raw, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            '    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
            '    Typed = Table.TransformColumnTypes(Headers, {'+mtypes+'}, "en-US")',
            'in', '    Typed']

    def table(name, fields, expression):
        cols=[]
        for col, dtype in fields.items():
            c = {'name':col, 'dataType':dtype, 'sourceColumn':col,
                 'lineageTag':identity(name+'.'+col),'summarizeBy':'none'}
            if dtype=='int64':
                c['formatString']='0'
            elif dtype=='double':
                c['formatString']='0.00'
            if dtype=='int64':
                c['isHidden']=True
            cols.append(c)
        return {'name':name,'lineageTag':identity(name),'columns':cols,
                'partitions':[{'name':name,'mode':'import','source':{'type':'m','expression':expression}}]}
    feedback = table('Operations',types,expr)
    feedback['measures']=[{'name':k,'expression':d,'formatString':fmt,'lineageTag':identity('dax.'+k)}
                          for k,(d,fmt) in DAX.items()]
    return {'name':'Relay','compatibilityLevel':1600,
            'model':{'culture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3',
                     'sourceQueryCulture':'en-US','tables':[feedback],
                     'annotations':[{'name':'PBI_QueryOrder','value':'["Operations"]'}]}}


def lit(v):
    if isinstance(v,bool):
        text=str(v).lower()
    elif isinstance(v,str):
        text="'"+v.replace("'","''")+"'"
    else:
        text=str(v)+'D'
    return {'expr':{'Literal':{'Value':text}}}


def color(v):
    return {'solid':{'color':lit(v)}}


def props(**values):
    return [{'properties':{k:(v if isinstance(v,dict) else lit(v)) for k,v in values.items()}}]


def default(**values):
    result=props(**values)
    result[0]['selector']={'id':'default'}
    return result


def projection(name):
    src='Operations'
    kind='Measure' if name in DAX else 'Column'
    return {'field':{kind:{'Expression':{'SourceRef':{'Entity':src}},'Property':name}},
            'queryRef':src+'.'+name,'nativeQueryRef':name}


class Page:
    def __init__(self,folder,label):
        self.key=identity(label).replace('-','')[:20]
        self.path=folder/self.key
        self.doc={**schema('page','2.0.0'),'name':self.key,'displayName':label,'width':1280,
                  'height':800,'displayOption':'FitToPage',
                  'objects':{'background':props(color=color('#F3F6FB'),transparency=0)}}
        self.items=[]

    def visual(self,kind,pos,title='',sort=None,objects=None,**roles):
        i=len(self.items)+1
        key=identity(self.key+str(i)).replace('-','')[:20]
        x,y,w,h=pos
        text=kind=='textbox'
        container={'background':props(show=not text,color=color('#FFFFFF'),transparency=0),
                   'border':props(show=not text,color=color('#E0E4EE'),radius=12),
                   'padding':props(top=8,bottom=8,left=12,right=12)}
        if title:
            container['title']=props(show=True,text=title,fontSize=13,bold=True,fontColor=color(INK))
        v={'visualType':kind,'visualContainerObjects':container}
        if roles:
            state={}
            for role,fields in roles.items():
                arr=[projection(c) for c in fields]
                if role=='Category':
                    arr[0]['active']=True
                state[role]={'projections':arr}
            v['query']={'queryState':state}
            if sort:
                v['query']['sortDefinition']={'sort':[{'field':projection(sort[0])['field'],'direction':sort[1]}]}
        if objects:
            v['objects']=objects
        self.items.append((key,kind))
        save(self.path/'visuals'/key/'visual.json',{**schema('visualContainer','2.1.0'),
             'name':key,'position':dict(x=x,y=y,z=i*1000,tabOrder=i*1000,width=w,height=h),'visual':v})

    def text(self,pos,*lines):
        pp=[{'textRuns':[{'value':s,'textStyle':{'fontFamily':'Segoe UI Semibold' if sz>15 else 'Segoe UI',
             'fontSize':str(sz)+'px','color':tone}}],'horizontalTextAlignment':'left'} for s,sz,tone in lines]
        self.visual('textbox',pos,objects={'general':[{'properties':{'paragraphs':pp}}]})

    def cards(self,fields):
        self.visual('cardVisual',(24,108,1232,108),Data=fields,objects={
            'value':default(fontSize=23,fontColor=color(PURPLE)),
            'label':default(fontSize=11),
            'padding':default(paddingUniform=6),'layout':default(paddingUniform=0)})

    def slicer(self,pos,field,label):
        self.visual('slicer',pos,Values=[field],objects={'data':props(mode='Dropdown'),
            'header':props(show=True,text=label),'selection':props(selectAllCheckboxEnabled=False)})

    def table(self,pos,title,fields,sort):
        self.visual('tableEx',pos,title,Values=fields,sort=sort,
                    objects={'grid':props(rowPadding=5),'columnHeaders':props(fontSize=11,bold=True),
                             'values':props(fontSize=11),'total':props(totals=False)})

    def finish(self,fixed=False):
        if fixed:
            self.doc['visualInteractions']=[{'source':s,'target':t,'type':'NoFilter'}
                for s,k in self.items if k in ('tableEx','lineChart','clusteredBarChart')
                for t,v in self.items if t!=s and v!='textbox']
        save(self.path/'page.json',self.doc)

def make_powerbi(root,data,types):
    report=root/'Relay.Report'
    folder=report/'definition'
    semantic=root/'Relay.SemanticModel'
    save(root/'Relay.pbip',{'$schema':SCHEMA+'pbip/pbipProperties/1.0.0/schema.json',
         'version':'1.0','artifacts':[{'report':{'path':report.name}}],'settings':{'enableAutoRecovery':True}})
    save(report/'definition.pbir',{'$schema':SCHEMA+'item/report/definitionProperties/2.0.0/schema.json',
         'version':'4.0','datasetReference':{'byPath':{'path':'../'+semantic.name}}})
    save(semantic/'definition.pbism',{'$schema':SCHEMA+'item/semanticModel/definitionProperties/1.0.0/schema.json',
         'version':'1.0','settings':{'qnaEnabled':False}})
    save(semantic/'model.bim',model_file(data,types))
    save(folder/'version.json',{**schema('versionMetadata'),'version':'2.0.0'})
    theme='Relay.json'
    save(report/'StaticResources'/'RegisteredResources'/theme,
        {'name':'Relay','dataColors':[PURPLE,TEAL,'#EF765D','#5285D7','#D59926','#9172CC','#009DB7','#637198'],
         'background':'#FFFFFF','foreground':INK,'tableAccent':PURPLE,
         'good':TEAL,'neutral':'#DC961A','bad':'#CE4F49'})
    save(folder/'report.json',{**schema('report','3.0.0'),
         'themeCollection':{'customTheme':{'name':theme,'type':'RegisteredResources',
                'reportVersionAtImport':{'visual':'2.1.0','page':'2.0.0','report':'3.0.0'}}},
         'resourcePackages':[{'name':'RegisteredResources','type':'RegisteredResources',
                'items':[{'name':theme,'path':theme,'type':'CustomTheme'}]}]})
    a=Page(folder/'pages','Demand and inventory')
    a.text((22,12,905,86),('Relay   /   Demand and inventory',27,INK),
           ('Olist   •   Twelve selected categories   •   Weekly backtest from 4 June to 26 August 2018',15,MUTE))
    a.slicer((950,14,306,80),'Category','Category')
    a.cards(['Units ordered','Forecast','WAPE','Prior week WAPE','Order now'])
    a.visual('lineChart',(24,232,700,282),'Actual and predicted units by week',
             Category=['Week'],Y=['Units ordered','Forecast'],sort=('Week','Ascending'),
             objects={'legend':props(show=True,position='Top'),'categoryAxis':props(axisType='Categorical'),
                      'valueAxis':props(start=0,showAxisTitle=False)})
    a.visual('clusteredBarChart',(740,232,516,282),'Replenishment units   /   Simulated 27 August plan',
             Category=['Category'],Y=['Order now'],sort=('Order now','Descending'),
             objects={'labels':props(show=True)})
    a.table((24,528,1232,210),'Backtest results and default inventory scenario',
            ['Category','Units ordered','Forecast','WAPE','Prior week WAPE','Stock','Order now','Savings BRL'],
            ('Savings BRL','Descending'))
    a.text((18,745,1244,48),('Stock, quantities to order and savings use scenario assumptions. The web planner changes those assumptions. Source · Olist, CC BY-NC-SA 4.0.',14,MUTE))
    a.finish(fixed=True)
    b=Page(folder/'pages','Delivery risk')
    b.text((22,12,890,86),('Relay   /   Delivery risk',27,INK),
           ('Single-seller delivered orders across all categories. The top 10% by score form the review list.',15,MUTE))
    b.slicer((970,14,286,80),'State','Destination state')
    b.cards(['Delivered','Late arrivals','Late share','Reviewed','Delays found'])
    b.visual('clusteredBarChart',(24,232,540,506),'Late orders by destination state',
             Category=['State'],Y=['Late arrivals'],sort=('Late arrivals','Descending'),objects={'labels':props(show=True)})
    b.table((580,232,676,506),'Review list performance by destination',
            ['State','Delivered','Late share','Average days','Reviewed','Delays found','Recall'],('Delivered','Descending'))
    b.text((18,745,1244,48),('States with few orders have volatile rates. Late means after the promised calendar day. Source · Olist, CC BY-NC-SA 4.0.',14,MUTE))
    b.finish(fixed=True)
    save(folder/'pages'/'pages.json',{**schema('pagesMetadata'),'pageOrder':[a.key,b.key],'activePageName':a.key})
