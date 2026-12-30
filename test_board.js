// Run with node --test test_board.js. Exercise the actual inline board handlers.
const test = require('node:test')
const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const script = fs.readFileSync(__dirname+'/board.html','utf8').split('<script>')[1].split('</script>')[0]
function table(moves){
  const elements = {}
  const getElementById = id => elements[id] ??= {querySelector(){return {}},replaceChildren(){},append(){}}
  const board = [0,7,3,...Array(15).fill(0),-3,-3,-2,-1,-3,-1,-2,0]
  const snapshot = {board,side:1,dice:[2,6],ply:1,moves,messages:[],score:[0,0,0,0],
    timeline:[{board,side:-1,dice:[1,2],play:'19/20 19/21'}]}
  const context=vm.createContext({document:{getElementById},snapshot})
  vm.runInContext(script.trim().replace(/login\(\)$/,'')+'\nstate=snapshot;render()',context)
  return {elements, run:code=>vm.runInContext(code,context)}
}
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
  elements.undo.onclick()
  assert.equal(elements.play.disabled,true)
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

