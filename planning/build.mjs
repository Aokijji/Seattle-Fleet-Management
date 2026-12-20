import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool';
import fs from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('./.build/',import.meta.url)));
const rows=JSON.parse(await fs.readFile('data.json','utf8')), d=rows.filter(r=>['Past Due','Due This Year','Upcoming'].includes(r[6])), n=d.length+7;
const wb=Workbook.create({defaultFont:'Helvetica Neue'}), names=['Funding','Forecast','Assumptions','Candidates','Audit'];
const [u,f,a,c,h]=names.map(s=>wb.worksheets.add(s));
const dark='#123D32',green='#007A53',light='#DBF3E8',cash='"$"#,##0;("$"#,##0);"-"',pct='0.0%',num='#,##0',date='mmm d, yyyy';
const R=(s,r)=>s.getRange(r),put=(s,r,x)=>R(s,r).values=[[x]],form=(s,r,x)=>R(s,r).formulas=[['='+x]],fmt=(s,r,x)=>R(s,r).setNumberFormat(x),col=i=>String.fromCharCode(66+i);
function setup(s,title,widths,end){
 s.showGridLines=false;s.tabColor=s===a?'#82CFAD':s===u||s===f?dark:'#738D87';
 const last=col(widths.length-1),z=R(s,'A1:'+last+end);
 z.format.font={name:'Helvetica Neue',size:10,color:'#102D26'};z.format.rowHeight=19;z.format.verticalAlignment='center';
 R(s,'A1').format.columnWidth=2;widths.forEach((w,i)=>R(s,col(i)+'1').format.columnWidth=w);
 put(s,'B2',title);put(s,'B3',s.name);R(s,'B2').format.font={size:14,bold:true,color:dark,name:'Helvetica Neue'};R(s,'B2').format.rowHeight=26;R(s,'B2:'+last+'2').format.borders={bottom:{style:'thin',color:'#65B69C'}};R(s,'B3').format.font.color=green;R(s,'A4').format.rowHeight=7
}
function head(s,k,labels,end,table){
 const last=col(labels.length-1),r=R(s,'B'+k+':'+last+k);r.values=[labels];
 if(table){let t=s.tables.add('B'+k+':'+last+end,true,table);t.style='TableStyleMedium4';t.showFilterButton=true}
 r.format.fill=dark;r.format.font={bold:true,color:'#FFFFFF',size:10,name:'Helvetica Neue'};r.format.wrapText=true;r.format.rowHeight=38;r.format.horizontalAlignment='center';mark(s,k)
}
function mark(s,i){put(s,'A'+i,'x');R(s,'A'+i).format.font.color='#B5CDC5'}
function band(s,i,label,last){put(s,'B'+i,label);let r=R(s,'B'+i+':'+last+i);r.format.fill=light;r.format.font.bold=true;mark(s,i)}
function note(s,i,t){put(s,'B'+i,t);R(s,'B'+i).format.font.italic=true}
const snapshot=new Date(rows[0][0]+'T00:00:00Z'),year=snapshot.getUTCFullYear();
setup(c,'Seattle fleet replacement candidates',[17,15,34,13,19,13,18,19,19,19,20,18,18,19,20],n);
put(c,'B5','Source: public.fleet_replacement_plan    /    Seattle active fleet    /    Release '+rows[0][1]);
note(c,6,'Columns J to L show cumulative historical cost. Columns N to P show the funding decision at Budget B. Estimated prices exclude future inflation.');
head(c,7,['Asset ID','Department','Equipment type','Due year','Status','Years late','Department overdue %','In-service cost','Oldest first','Lowest cost','Department first','Estimated price','Budget B oldest','Budget B cheapest','Budget B dept.'],n,'PlanningAssets');
R(c,'B8:L'+n).values=d.map(r=>r.slice(2));fmt(c,'H8:H'+n,pct);fmt(c,'I8:L'+n,'"$"#,##0.00');c.freezePanes.freezeRows(7);
R(c,'M8:P'+n).formulas=d.map((r,i)=>{let j=i+8;return ['=IF(Assumptions!$D$9<>"OK","Check input",IF(I'+j+'>0,I'+j+'*Assumptions!$C$9,"No price"))',...['J','K','L'].map(x=>'=IF(F'+j+'<>"Past Due","Outside backlog",IF(OR(Assumptions!$D$7<>"OK",Assumptions!$D$9<>"OK"),"Check input",IF('+x+j+'>0,IF('+x+j+'*Assumptions!$C$9<=Assumptions!$C$7,"Funded","Deferred"),"No price")))')]})
fmt(c,'M8:M'+n,cash);R(c,'M8:P'+n).format.font.color=green;R(c,'N8:P'+n).conditionalFormats.addCustom('=N8="Funded"',{fill:light,font:{bold:true,color:dark}});
setup(a,'Funding and price assumptions',[32,22,21,85],24)
head(a,5,['Planning input','Value','Input check','Interpretation'])
const inputs=[['Budget A',10000000,'One-time cap for past-due assets only.'],['Budget B',25000000,'The middle cap also sets the default annual appropriation.'],['Budget C',50000000,'Each budget is an independent alternative.'],['Replacement factor',1.25,'Historical in-service cost times this factor estimates a replacement today.'],['Annual price growth',.03,'Compound annually from the snapshot year. Zero means flat prices.'],['Annual forecast budget',null,'Each year starts with this amount. Unused funds expire.']];
inputs.forEach(([label,x,info],i)=>{let j=i+6;put(a,'B'+j,label);put(a,'E'+j,info);if(x!==null)put(a,'C'+j,x);else form(a,'C11','IF(D7="OK",C7,"")');form(a,'D'+j,'IF(AND(COUNT(C'+j+')=1,C'+j+(i===3?'>0':'>=0')+'),"OK","Check input")')});
fmt(a,'C6:C11',cash);fmt(a,'C9','0.00"x"');fmt(a,'C10',pct);R(a,'D6:D11').format.horizontalAlignment='center';R(a,'C6:C10').format.fill='#FFF0BC';R(a,'C6:C10').format.font.color='#004BD1';
R(a,'D6:D11').conditionalFormats.addCustom('=D6<>"OK"',{fill:'#FFDDDD',font:{color:'#982222',bold:true}})
band(a,13,'Source release and scope','E')
const cnt=s=>rows.filter(x=>x[6]===s).length;
R(a,'B14:C20').values=[['Snapshot date',snapshot],['Assets in release',rows.length],['Unknown year',cnt('Unknown')],['Beyond five years',cnt('Outside Window')],['Past due',cnt('Past Due')],['Due this year',cnt('Due This Year')],['Upcoming',cnt('Upcoming')]]
fmt(a,'C14',date);fmt(a,'C15:C20',num)
put(a,'E14','PostgreSQL active_fleet, latest source release only.');put(a,'E15','Budget and price inputs are hypothetical. Seattle has not supplied quotes.');put(a,'E16','Missing and nonpositive years have no scheduled cost.');put(a,'E17','The model excludes these assets from the planning horizon.');put(a,'E18','Funding compares past-due assets with positive historical costs.');put(a,'E19','The current-year group appears separately from the five future years.');put(a,'E20','The forecast excludes unmet demand carried over from earlier years.')
const rg=x=>'Candidates!$'+x+'$8:$'+x+'$'+n;
setup(u,'Seattle fleet replacement funding',[26,17,13,13,15,18,17,17,16,18,18,19],27)
note(u,5,'Compare each funding order at the same budget. A strict queue stops at the first unaffordable asset. The remaining count includes assets awaiting prices.')
head(u,7,['Priority order','Budget','Funded','Remaining','Backlog funded','Spend','Unused funds','Years late funded','6+ years funded','Price needed','Snapshot','Funding gap'],16,'FundingResults')
band(u,18,'Backlog cost and coverage','M')
R(u,'B19:B22').values=[['Past-due assets'],['Priced assets'],['Awaiting price'],['Modeled cost']];form(u,'C19','Assumptions!C18');form(u,'C20','COUNTIFS('+rg('F')+',"Past Due",'+rg('I')+',">0")');form(u,'C21','C19-C20');form(u,'C22','IF(Assumptions!D9="OK",SUMIFS('+rg('I')+','+rg('F')+',"Past Due",'+rg('I')+',">0")*Assumptions!C9,"Input needed")');fmt(u,'C22',cash)
put(u,'E19','Funding gap covers priced assets only. It equals modeled cost less the available budget, floored at zero.')
put(u,'E20','Years late funded adds up the years overdue across funded assets. Higher values target more accumulated delay.')
put(u,'E21','Department priority starts with the highest share overdue in the full department fleet, then the longest delays.')
put(u,'E22','Treat a past replacement estimate as a reason to review the asset. Physical condition is unknown.')
for(let i=0;i<9;i++){
 const j=i+8,k=6+Math.floor(i/3),t=rg('JKL'[i%3]),crit=t+',">0",'+t+',"<="&C'+j+'/Assumptions!$C$9',safe=x=>'IF(COUNT(C'+j+')=1,'+x+',"Input needed")'
 put(u,'B'+j,['Most overdue','Lowest cost','Department share'][i%3])
 const fs=['IF(AND(Assumptions!D'+k+'="OK",Assumptions!D9="OK"),Assumptions!C'+k+',"Input needed")',safe('COUNTIFS('+crit+')'),safe('$C$19-D'+j),safe('IF($C$19=0,"n.a.",D'+j+'/$C$19)'),safe('SUMIFS('+rg('I')+','+crit+')*Assumptions!$C$9'),safe('C'+j+'-G'+j),safe('SUMIFS('+rg('G')+','+crit+')'),safe('COUNTIFS('+crit+','+rg('G')+',">=6")'),'$C$21','Assumptions!C14',safe('MAX(0,$C$22-C'+j+')')]
 R(u,'C'+j+':M'+j).formulas=[fs.map(x=>'='+x)]
}
for(const x of 'CGHM')fmt(u,x+'8:'+x+'16',cash);fmt(u,'F8:F16',pct);fmt(u,'L8:L16',date);fmt(u,'I8:I16',num)
setup(f,'Scheduled replacements and five-year costs',[19,14,15,19,15,19,19,18,17,16,18],26)
note(f,5,'The snapshot year is separate. The five-year forecast covers new demand only. Missing prices make these estimates partial.')
head(f,7,['Due year','Assets due','Unpriced','Historical cost','Years ahead','Estimated cost','Annual budget','Shortfall','Surplus','Growth','Snapshot'],13,'AnnualDemand')
for(let i=0;i<6;i++){
 let j=8+i,x='B'+j,criteria=rg('E')+','+x;
 let fs=['=YEAR(L'+j+')+'+i,'=COUNTIFS('+criteria+')','=C'+j+'-COUNTIFS('+criteria+','+rg('I')+',">0")','=SUMIFS('+rg('I')+','+criteria+','+rg('I')+',">0")','=B'+j+'-YEAR(L'+j+')','=IF(AND(Assumptions!D9="OK",COUNT(K'+j+')=1),E'+j+'*Assumptions!C9*(1+K'+j+')^F'+j+',"Input needed")','=IF(Assumptions!D11="OK",Assumptions!C11,"Input needed")',...['G@-H@','H@-G@'].map(e=>'=IF(COUNT(G@:H@)=2,MAX(0,'+e+'),"Input needed")'.replaceAll('@',j)).map(x=>x.replaceAll('@',j)),i?'=IF(Assumptions!D10="OK",Assumptions!C10,"Input needed")':'=0','=Assumptions!C14']
 R(f,'B'+j+':L'+j).formulas=[fs]
}
for(let x of 'EGHIJ')fmt(f,x+'8:'+x+'13',cash);fmt(f,'K8:K13',pct);fmt(f,'L8:L13',date)
band(f,15,'Five-year totals','L')
for(let x of 'CDEGHIJ'){let ref=x+'9:'+x+'13';form(f,x+16,'IF(COUNT('+ref+')=5,SUM('+ref+'),"Input needed")');if('EGHIJ'.includes(x))fmt(f,x+16,cash)}
put(f,'B16','Future only');put(f,'B18','Peak cost year');form(f,'C18','IF(COUNT(G9:G13)=5,INDEX(B9:B13,MATCH(MAX(G9:G13),G9:G13,0)),"n.a.")')
put(f,'B19','Peak cost');form(f,'C19','IF(COUNT(G9:G13)=5,MAX(G9:G13),"n.a.")');fmt(f,'C19',cash);R(f,'C1').format.columnWidth=19
note(f,21,'Change annual price growth on Assumptions to test inflation. Annual shortfalls do not use surplus from earlier years.')
band(a,22,'Inflation sensitivity','E')
put(a,'B23','Lower growth');put(a,'C23',0);put(a,'B24','Higher growth');put(a,'C24',.05)
fmt(a,'C23:C24',pct);R(a,'C23:C24').format.fill='#FFF0BC';R(a,'C23:C24').format.font.color='#004BD1'
for(let j of [23,24])form(a,'D'+j,'IF(AND(COUNT(C'+j+')=1,C'+j+'>=0),"OK","Check input")')
head(f,23,['Price path','Growth','Year 1','Year 2','Year 3','Year 4','Year 5','Five-year cost','Snapshot'],26,'PriceSensitivity')
for(let [j,k,name] of [[24,23,'Lower'],[25,10,'Baseline'],[26,24,'Higher']]){
 put(f,'B'+j,name);form(f,'C'+j,'IF(Assumptions!D'+k+'="OK",Assumptions!C'+k+',"Input needed")')
 for(let y=0;y<5;y++)form(f,col(2+y)+j,k===10?'G'+(9+y):'IF(AND(Assumptions!D9="OK",COUNT($C'+j+')=1),E'+(9+y)+'*Assumptions!$C$9*(1+$C'+j+')^F'+(9+y)+',"Input needed")')
 form(f,'I'+j,'IF(COUNT(D'+j+':H'+j+')=5,SUM(D'+j+':H'+j+'),"Input needed")');form(f,'J'+j,'Assumptions!C14')
}
fmt(f,'C24:C26',pct);fmt(f,'D24:I26',cash);fmt(f,'J24:J26',date)
setup(h,'Reconciliation to the SQL release',[38,19,19,18,52],21)
head(h,5,['Control','Model','SQL or target','Difference','Expected result'])
let audit=[['Full release','COUNTA(Candidates!B8:B'+n+')+Assumptions!C16+Assumptions!C17','Assumptions!C15'],['Backlog','COUNTIFS('+rg('F')+',"Past Due")','Assumptions!C18'],['Current year','Forecast!C8','Assumptions!C19'],['Next five years','Forecast!C16','Assumptions!C20'],['Funding above budget','MAX(0,-MIN(Funding!H8:H16))','0'],['Annual cost reconciliation','Forecast!G16+Forecast!J16-Forecast!H16-Forecast!I16','0']]
audit.forEach(([name,x,y],i)=>{let j=i+6;put(h,'B'+j,name);form(h,'C'+j,i>=4?'IF(COUNT(Assumptions!C6:C10)=5,IF(COUNTIFS(Assumptions!D6:D10,"OK")=5,'+x+',"Check inputs"),"Check inputs")':x);form(h,'D'+j,y);form(h,'E'+j,'IF(COUNT(C'+j+':D'+j+')=2,ROUND(C'+j+'-D'+j+',2),"Check inputs")');put(h,'F'+j,'Zero difference')})
fmt(h,'C6:E11','#,##0.00');R(h,'E6:E11').conditionalFormats.addCustom('=E6<>0',{fill:'#FFE4E4',font:{bold:true,color:'#AB1010'}})
band(h,13,'Use the saved results in Power BI','F')
note(h,14,'FundingResults contains one row per budget and strategy. Filter to a single strategy and budget before totaling funded assets.')
note(h,15,'AnnualDemand contains one row per year. Filter Years ahead to 1 through 5 for the forecast.')
note(h,16,'Save Excel after changing assumptions. A Power BI refresh reads the saved table values.')
wb.recalculate()
const path='Seattle Fleet Replacement Planning.xlsx'
await (await SpreadsheetFile.exportXlsx(wb)).save(path)
console.log('saved')
for(let [i,s] of [u,f,a,c,h].entries()){let img=await wb.render({sheetName:s.name,range:['A1:M22','A1:L26','A1:E24','A1:P12','A1:F16'][i],scale:.75});await fs.writeFile(s.name+'.png',new Uint8Array(await img.arrayBuffer()))}
let rb=await SpreadsheetFile.importXlsx(await FileBlob.load(path))
const get=(name,range)=>R(rb.worksheets.getItem(name),range)
console.log('reopen',get('Funding','C11:H11').values,get('Forecast','B13:J13').values,get('Audit','E6:E11').values)
const dest='../../outputs/fleet-planning/';
await fs.mkdir(dest,{recursive:true});
await fs.copyFile(path,dest+'Seattle Fleet '+rows[0][0]+' '+Date.now()+'.xlsx')
