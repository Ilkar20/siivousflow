export type Employee = {id:number;name:string;active:boolean};
export type Site = {id:number;name:string;address:string;active:boolean};
export type ShiftStatus = 'planned'|'in_progress'|'completed'|'unassigned';
export type Shift = {id:number;employee_id:number|null;site_id:number;start_time:string;end_time:string;status:ShiftStatus};
export type Absence = {id:number;employee_id:number;start_time:string;end_time:string;reason:string};
export type Substitute = {id:number;name:string};
export type ShiftPayload = Omit<Shift,'id'>;
export type AbsenceResult = {absence:Absence;released_shift_ids:number[]};
export class ApiError extends Error {constructor(public status:number,message:string){super(message);this.name='ApiError';}}
const API_BASE_URL=(import.meta.env.VITE_API_BASE_URL??'').replace(/\/+$/,'');
export async function request<T>(path:string,method='GET',body?:unknown):Promise<T>{
  let response:Response;
  try {response=await fetch(`${API_BASE_URL}/api${path}`,{method,headers:body===undefined?undefined:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});}
  catch {throw new ApiError(0,'Palvelimeen ei saada yhteyttä. Tarkista Docker-kontit.');}
  if(!response.ok){let detail='Pyyntö epäonnistui';try{const payload=await response.json();detail=typeof payload.detail==='string'?payload.detail:Array.isArray(payload.detail)?payload.detail.map((e:{msg?:string})=>e.msg||'Virheellinen arvo').join(', '):detail;}catch{/* non-JSON response */}throw new ApiError(response.status,`${detail} (HTTP ${response.status})`);}
  if(response.status===204)return undefined as T;
  return response.json() as Promise<T>;
}
export const api={
 employees:()=>request<Employee[]>('/employees'), employeeCreate:(v:Omit<Employee,'id'>)=>request<Employee>('/employees','POST',v),employeePatch:(id:number,v:Partial<Omit<Employee,'id'>>)=>request<Employee>(`/employees/${id}`,'PATCH',v),employeeDelete:(id:number)=>request<void>(`/employees/${id}`,'DELETE'),
 sites:()=>request<Site[]>('/sites'),siteCreate:(v:Omit<Site,'id'>)=>request<Site>('/sites','POST',v),sitePatch:(id:number,v:Partial<Omit<Site,'id'>>)=>request<Site>(`/sites/${id}`,'PATCH',v),siteDelete:(id:number)=>request<void>(`/sites/${id}`,'DELETE'),
 shifts:()=>request<Shift[]>('/shifts'),shiftCreate:(v:ShiftPayload)=>request<Shift>('/shifts','POST',v),shiftPatch:(id:number,v:Partial<ShiftPayload>)=>request<Shift>(`/shifts/${id}`,'PATCH',v),shiftDelete:(id:number)=>request<void>(`/shifts/${id}`,'DELETE'),
 absences:()=>request<Absence[]>('/absences'),absenceCreate:(v:Omit<Absence,'id'>)=>request<AbsenceResult>('/absences','POST',v),absenceDelete:(id:number)=>request<void>(`/absences/${id}`,'DELETE'),
 substitutes:(id:number)=>request<Substitute[]>(`/shifts/${id}/substitutes`),assign:(id:number,employee_id:number)=>request<{shift_id:number;employee_id:number;status:string}>(`/shifts/${id}/assign`,'POST',{employee_id}),
};
