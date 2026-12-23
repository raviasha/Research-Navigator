// Short-lived demo session per browser tab. The service resolves roles and permissions.
export type State = any
export type Act = (action: string, payload?: any) => Promise<State>
let token = sessionStorage.getItem('rn-token') || ''
async function request(path:string, body?:unknown, method?:string, retry=true):Promise<any>{
  const res = await fetch('/api'+path,{
    method: method || (body===undefined?'GET':'POST'),
    headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},
    body:body===undefined?undefined:JSON.stringify(body)
  })
  if (res.status===401 && retry && !path.startsWith('/session') && !body) {
    await login('Alex')
    return request(path,body,method,false)
  }
  const val = await res.json().catch(()=>({detail:'Service unavailable'}))
  if(!res.ok){
    const e:any = new Error(typeof val.detail==='string'?val.detail:'Invalid request. Check all fields.')
    if(val.current)e.current=val.current
    throw e
  }
  return val
}
async function login(actor:string){
  token=(await request('/session',{actor})).token
  sessionStorage.setItem('rn-token',token)
}
export async function getState(id?:string):Promise<State>{
  if(!token) await login('Alex')
  return request('/projects/'+(id||'demo'))
}
export async function switchAccount(actor:string):Promise<State>{
  await login(actor)
  return getState(sessionStorage.getItem('rn-project')||'demo')
}
export const createProject=(name:string,isPrivate:boolean):Promise<State>=>request('/projects',{name,private:isPrivate})
export const command=(state:State,action:string,payload:any={}):Promise<State>=>request('/projects/'+state.id,{revision:state.revision,action,payload})
export const snapshot=(id:string,revision:number):Promise<State>=>request('/projects/'+id+'/history/'+revision)
export const download=(state:State,kind:string):Promise<any>=>request('/projects/'+state.id+'/export/'+kind)
export const assuranceReplay=(rules:string[])=>request("/assurance/fixture",{rules})
export const installedModels=():Promise<string[]>=>request("/local-models")
