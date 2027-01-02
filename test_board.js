// Run with node --test test_board.js. Exercise the actual inline board handlers.
const test = require('node:test')
const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const script = fs.readFileSync(__dirname+'/board.html','utf8').split('<script>')[1].split('</script>')[0]
function table(moves){
  const elements = {}
  const getElementById = id => elements[id] ??= {querySelector(){return this.button??={}},replaceChildren(){},append(){},close(){},showModal(){}}
  const board = [0,7,3,...Array(15).fill(0),-3,-3,-2,-1,-3,-1,-2,0]
  const snapshot = {board,side:1,dice:[2,6],ply:1,moves,messages:[],score:[0,0,0,0],match:{length:3,number:1,white:0,black:0},
    timeline:[{board,side:-1,dice:[1,2],play:'19/20 19/21'}]}
  const context=vm.createContext({document:{getElementById,querySelectorAll:()=>[elements.message,elements.chat.button]},snapshot,matchMedia:()=>({matches:true})})
  vm.runInContext(script.trim().replace(/login\(\)$/,'')+'\nstate=snapshot;render()',context)
  return {elements, run:code=>vm.runInContext(code,context)}
}
test('match dialogs and scoreboard distinguish a points target from a game count',()=>{
  const {elements,run}=table([[]])
  assert.equal(elements.match.textContent,'GAME 1 OF 3')
  run("let sent;run=(action,data)=>{sent={action,...data}};$('matchMode').value='points';$('length').valueAsNumber=4")
  elements.login.onsubmit({preventDefault(){}})
  assert.equal(run('sent.match_mode'),'points')
  assert.equal(run('sent.length'),4)
  run("Object.assign(state.match,{mode:'points',length:4,number:5});state.winner=1;render()")
  assert.equal(elements.match.textContent,'FIRST TO 4 POINTS')
  assert.equal(elements.play.textContent,'Next game')
  run('state.match.finished=true;render();submitTurn()')
  assert.equal(elements.newMode.value,'points')
  assert.equal(elements.newLength.value,4)
  elements.newMode.value='games'
  elements.newLength.valueAsNumber=2
  elements.matchForm.onsubmit({preventDefault(){}})
  assert.equal(run('sent.match_mode'),'games')
  assert.equal(run('sent.length'),2)
})

test('Table talk renders the original human text, one BitNet voice and silence',()=>{
  const {elements,run}=table([[]])
  const lines=[]
  elements.messages.replaceChildren=()=>{lines.length=0}
  elements.messages.append=p=>lines.push(p.textContent)
  run("document.createElement=()=>({});state.messages=[['You','You: Who just bore off two checkers?']];render()")
  assert.deepEqual(lines,['You · You: Who just bore off two checkers?'])
  run("state.messages.push(['BitNet','You rolled well!']);render()")
  assert.deepEqual(lines,['You · You: Who just bore off two checkers?','BitNet · You rolled well!'])
})

test('same score distinguishes fixed games from points still needed',()=>{
  const {elements,run}=table([[]])
  run("Object.assign(state.match,{mode:'games',number:2,white:5,black:0,finished:false});render()")
  assert.equal(elements.match.textContent,'GAME 2 OF 3')
  assert.equal(elements.needed.hidden,true)
  assert.equal(elements.modes,undefined)
  run("Object.assign(state.match,{mode:'points',length:7});render()")
  assert.equal(elements.match.textContent,'FIRST TO 7 POINTS')
  assert.equal(elements.needed.textContent,'Points needed · You 2 · BitNet 7')
  assert.equal(elements.needed.hidden,false)
  run("Object.assign(state.match,{white:8,finished:true});render()")
  assert.equal(elements.needed.hidden,true)
  assert.equal(elements.needed.textContent,'')
})
test('saved player settings cannot be mistaken for new match options',()=>{
  const {elements,run}=table([[]])
  elements.profiles.options=[{value:''},{value:'Matt'}]
  elements.profiles.value='Matt'
  elements.profiles.onchange()
  assert.equal(elements.startSettings.hidden,true)
  assert.equal(elements.startSettings.disabled,true)
  assert.equal(elements.resumeNote.hidden,false)
  run("$('player').value='New';updateProfile()")
  assert.equal(elements.startSettings.hidden,false)
  assert.equal(elements.startSettings.disabled,false)
})

test('end match requires confirmation and is hidden during history and after a match',()=>{
  const {elements,run}=table([[[2,0,2]]])
  run('let sent;run=(action,data)=>{sent={action,...data}};choose(2)')
  assert.equal(elements.endMatch.hidden,false)
  elements.endMatch.onclick()
  assert.equal(elements.endNote.hidden,false)
  elements.cancelMatch.onclick()
  assert.equal(run('sent'),undefined)
  assert.equal(run('source'),2)
  elements.endMatch.onclick()
  elements.newMode.value='points'
  elements.newLength.valueAsNumber=7
  elements.matchForm.onsubmit({preventDefault(){}})
  assert.equal(run('sent.action'),'endMatch')
  assert.equal(run('sent.match_mode'),'points')
  assert.equal(run('sent.length'),7)
  elements.prev.onclick()
  assert.equal(elements.endMatch.hidden,true)
  run('frames=null;state.match.finished=true;render()')
  assert.equal(elements.endMatch.hidden,true)
})

test('typing while thinking keeps the draft and blocks Send and Enter',async()=>{
  const {elements,run}=table([[]])
  const submit=()=>elements.chat.onsubmit({preventDefault(){}})
  run('let sent=[];api=async(action,data)=>{sent.push(data.message);return snapshot};lock(true)')
  elements.message.value="don't be so sure"
  assert.equal(elements.message.disabled,false)
  assert.equal(elements.chat.button.disabled,true)
  submit()
  assert.equal(elements.message.value,"don't be so sure")
  assert.equal(run('sent.length'),0)
  run('lock(false);render()')
  submit()
  assert.equal(elements.message.value,'')
  assert.equal(run('sent[0]'),"don't be so sure")
  elements.message.value='Next draft'
  submit()
  await new Promise(resolve=>setImmediate(resolve))
  assert.equal(run('sent.length'),1)
  assert.equal(elements.message.value,'Next draft')
  assert.equal(elements.chat.button.disabled,false)
})

test('two orders of 2 and 6 bear off exactly the same pair',()=>{
  const {elements,run}=table([[[2,0,2],[2,0,6]],[[2,0,6],[2,0,2]]])
  run('choose(2);choose(0)')
  assert.equal(elements.play.disabled,true)
  run('choose(2);choose(0)')
  assert.equal(elements.play.disabled,false)
  assert.equal(run('completedTurn()'),0)
  assert.equal(elements.white.textContent,'7 off')
  elements.prev.onclick()
  assert.equal(elements.play.hidden,true)
  assert.equal(elements.slider.max,1)
  elements.next.onclick()
  assert.equal(elements.play.hidden,false)
  assert.equal(elements.play.disabled,false)
  run('choose(0)')
  assert.equal(elements.play.disabled,true)
})
test('invalid clicks clear selection, other legal sources switch, auto waits for all steps',()=>{
  const {elements,run}=table([[[2,1,1],[1,0,2]],[[1,0,2],[2,1,1]]])
  run('choose(1);choose(2)')
  assert.equal(run('source'),2)
  assert.equal(run('prefix.length'),0)
  run('choose(19)')
  assert.equal(run('source'),null)
  run('choose(2);choose(null)')
  assert.equal(run('source'),null)
  run('let submissions=[];submitTurn=()=>submissions.push(completedTurn())')
  elements.auto.checked=true
  run('choose(2);choose(1)')
  assert.equal(run('submissions.length'),0)
  run('choose(1);choose(0)')
  assert.equal(run('submissions.length'),1)
  assert.equal(run('submissions[0]'),0)
})
test('8 to a full point 6 lands even when the stack is also playable',()=>{
  const {elements,run}=table([[[8,6,2],[6,3,3]],[[6,3,3],[8,6,2]]])
  run('state.board=Array(26).fill(0);state.board[8]=4;state.board[6]=6;state.dice=[3,2];render()')
  const click=n=>elements.board.onclick({target:{closest:selector=>
    selector==='[data-p]'?{dataset:{p:String(n)}}:{}}})
  click(8)
  click(6)
  assert.equal(run('source'),null)
  assert.equal(run('JSON.stringify(prefix)'),'[[8,6]]')
  assert.match(elements.board.innerHTML,/data-p="6"[^>]*><rect x="428" y="325" width="60" height="275"/)
  assert.match(elements.board.innerHTML,/>7<\/text>/)
  click(6)
  click(3)
  assert.equal(run('completedTurn()'),0)
  assert.equal(elements.play.disabled,false)
})

test('a unique forced move still requires completion, a pass does not',()=>{
  const {elements,run}=table([[[2,0,2]]])
  assert.equal(elements.play.disabled,true)
  run('choose(2);choose(0)')
  assert.equal(elements.play.disabled,false)
  const pass=table([[]])
  assert.equal(pass.elements.play.disabled,false)
  assert.equal(pass.elements.play.textContent,'Pass turn')
})

