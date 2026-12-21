// Keep application notes independent of the user's collection labels.
const defaultGroups=[
 {id:'interest',name:'感兴趣'},
 {id:'applied',name:'已申请'},
 {id:'pending',name:'轮招待定'}
]
let groups,hideSaved,collectionView,dragId=null
// Migrate only the original default label. Membership is keyed by stable IDs.
function loadGroups(){
 const stored=read('groups',defaultGroups)
 const pending=stored.find(g=>g.id==='pending')
 if(pending?.name==='\u8bba招待定'){
  pending.name=defaultGroups.find(g=>g.id==='pending').name
  save('groups',stored)
 }
 return stored
}
function initCollections(){
 groups=loadGroups()
 hideSaved=read('hideSaved',false)
 collectionView=read('collectionView','board')
}
const groupFor=id=>groups.find(g=>g.id===saved[id]?.group)||groups[0]
const groupIcon=g=>({interest:'Heart',applied:'Send',pending:'Hourglass'}[g.id]||'FolderHeart')
const groupTone=g=>'tone-'+(defaultGroups.some(d=>d.id===g.id)?g.id:'custom')
const groupList=()=>groups.map(g=>[g.id,g.name])
function collectionHeading(){
 const count=Object.keys(saved).length
 return `<section class="heading collection-heading"><div><h1>个人项目收藏</h1>
 <p>共收藏 ${count} 个项目。点击分区标签或拖动卡片即可换区。</p></div>
 <div>${btn('editGroups','管理分区','Settings2','secondary','管理分区')}${btn('newGroup','新建分区','Plus','primary','新建分区')}</div></section>`
}
function groupTag(r){
 if(!saved[r.id])return ''
 const g=groupFor(r.id)
 return `<label class="group-tag ${groupTone(g)}" title="移动至其他分区 · ${esc(g.name)}"><span>${esc(g.name)}</span>${icon('ChevronDown',13)}
 <select data-group="${r.id}" aria-label="收藏分区">${options(groupList(),g.id)}</select></label>`
}
function mark(r){
 const on=!!saved[r.id]
 return `<div class="favorite">${groupTag(r)}${btn('bookmark',on?'取消收藏':'收藏','Heart','mark '+(on?'marked':''),'',`aria-pressed="${on}" data-id="${r.id}"`)}</div>`
}
function updateCollection(next,message,id){
 try{save('saved',next)}catch{
  toast('浏览器存储空间不足，收藏更改未保存')
  return false
 }
 saved=next
 if(page==='saved'){overview();filterBar()}
 results()
 const control=$('#drawer .detail .favorite')
 if(control&&id&&control.closest('.detail').dataset.id===id)control.outerHTML=mark({id})
 if(!drawer.open)toast(message)
 return true
}
function toggleFavorite(r){
 const next={...saved}
 const on=!!next[r.id]
 if(on)delete next[r.id]
 else next[r.id]={r,group:groups[0].id}
 updateCollection(next,on?'已取消收藏':'已收藏到「'+groups[0].name+'」',r.id)
}
function moveFavorite(id,to){
 const group=groups.find(g=>g.id===to)
 if(!group||!saved[id]||groupFor(id).id===to)return
 const next={...saved,[id]:{...saved[id],group:to}}
 updateCollection(next,'已移至「'+group.name+'」',id)
}
function collectionToolbar(){
 return `<div class="bar collection-bar"><h2>收藏项目 <small>${filtered.length}</small></h2>
 ${Object.values(filters).some(Boolean)?btn('reset','清空筛选','RotateCcw','clear','<span>重置</span>'):''}
 <div class="tools">${select('folder','全部分区','Layers3',groupList())}
 ${select('sort','最近收藏','ArrowDownWideNarrow',['最新发布','截止日期优先'],sort==='综合排序'?'':sort,'sort')}
 ${btn('export','导出收藏 CSV','Download','export','<span>导出</span>')}
 <div class="switch">${btn('board','分区视图','Columns3',collectionView==='board'?'selected':'')}${btn('collectionRows','列表视图','List',collectionView==='rows'?'selected':'')}</div></div></div>`
}
function collectionBoard(){
 $('#list').className='collection-board'
 const lanes=groups.filter(g=>!filters.folder||filters.folder===g.id)
 $('#list').innerHTML=lanes.map(g=>{
   const rows=filtered.filter(r=>groupFor(r.id).id===g.id)
   const empty=Object.values(filters).some(Boolean)?'当前条件下没有项目':g.id==='interest'?'在首页点击爱心，收藏想了解的项目':'将已收藏的项目移到这里'
   return `<section class="lane ${groupTone(g)}" data-lane="${g.id}">
   <div class="lane-head"><span>${icon(groupIcon(g),17)}</span><h3>${esc(g.name)}</h3><b>${rows.length}</b>
   ${btn('renameGroup','重命名分区','Pencil','rename','','data-folder="'+g.id+'"')}</div>
   <div class="lane-body">${rows.map(card).join('')||`<div class="lane-empty">${icon(groupIcon(g),26)}<p>${empty}</p>${g.id==='interest'?'<a href="#home">探索机会 '+icon('ArrowRight',15)+'</a>':''}</div>`}</div></section>`
 }).join('')
 $('#pages').innerHTML=''
}
function editGroups(){
 modal('管理分区',`<p>可以重命名任意分区。取消收藏或移动分区会保留申请追踪和备注。</p>
 <div class="group-manager">${groups.map(g=>`<div class="${groupTone(g)}">${icon(groupIcon(g))}<b>${esc(g.name)}</b>
 ${btn('renameGroup','重命名分区','Pencil','rename','','data-folder="'+g.id+'"')}
 ${defaultGroups.some(d=>d.id===g.id)?'':btn('deleteGroup','删除分区','Trash2','rename','','data-folder="'+g.id+'"')}</div>`).join('')}</div>
 ${btn('newGroup','新建分区','Plus','primary','新建分区')}`)
}
function nameGroup(id){
 const g=groups.find(g=>g.id===id)
 modal(g?'重命名分区':'新建分区',`<form id="group-form"><label for="groupName">分区名称</label>
 <input required maxlength="16" id="groupName" placeholder="例如：等待面试" value="${esc(g?.name)}">
 <p role="alert" class="urgent"></p><div class="dactions"><button class="primary" type="submit">保存</button>${btn('close','取消','','secondary','取消')}</div></form>`)
 $('#groupName').select()
 $('#group-form').onsubmit=e=>{
  e.preventDefault()
  const name=$('#groupName').value.trim()
  if(!name||groups.some(x=>x!==g&&x.name===name)){
   $('#group-form p').textContent=name?'已存在同名分区':'请输入分区名称'
   return
  }
  const next=g?groups.map(x=>x===g?{...g,name}:x):[...groups,{id:'g'+Date.now(),name}]
  save('groups',next);groups=next
  if(!g){delete filters.folder;collectionView='board';save('collectionView',collectionView)}
  drawer.close();render();toast(g?'分区已重命名':'已新建「'+name+'」')
 }
}
function deleteGroup(id){
 if(defaultGroups.some(g=>g.id===id)||!groups.some(g=>g.id===id))return
 if(!confirm('删除这个分区？其中的项目会移至「'+groups[0].name+'」，收藏和申请备注都会保留。'))return
 const next=Object.fromEntries(Object.entries(saved).map(([k,x])=>[k,x.group===id?{...x,group:groups[0].id}:x]))
 save('saved',next);saved=next
 groups=groups.filter(g=>g.id!==id);save('groups',groups)
 if(filters.folder===id)delete filters.folder
 drawer.close();render()
}
function endDrag(){
 dragId=null
 document.querySelectorAll('.dragging,.drop-target').forEach(el=>el.classList.remove('dragging','drop-target'))
}
document.addEventListener('dragstart',e=>{
 const article=e.target.closest('.lane article')
 if(!article)return
 dragId=article.dataset.id
 e.dataTransfer.effectAllowed='move'
 e.dataTransfer.setData('text/plain',dragId)
 article.classList.add('dragging')
})
document.addEventListener('dragover',e=>{
 const lane=e.target.closest('.lane')
 if(!dragId||!lane)return
 e.preventDefault()
 document.querySelectorAll('.lane').forEach(el=>el.classList.toggle('drop-target',el===lane))
})
document.addEventListener('drop',e=>{
 const lane=e.target.closest('.lane')
 if(!lane||!dragId)return
 e.preventDefault()
 const id=dragId
 endDrag()
 moveFavorite(id,lane.dataset.lane)
})
document.addEventListener('dragend',endDrag)
window.addEventListener('storage',e=>{
 if(!['radar-saved','radar-groups','radar-hideSaved'].includes(e.key))return
 saved=read('saved',{});groups=loadGroups();hideSaved=read('hideSaved',false)
 if(filters.folder&&!groups.some(g=>g.id===filters.folder))delete filters.folder
 if(!data)return
 const heart=$('#drawer .detail .favorite')
 if(heart)heart.outerHTML=mark({id:heart.closest('.detail').dataset.id})
 if(page==='saved'){overview();filterBar()}
 if(page!=='sources')results()
})
