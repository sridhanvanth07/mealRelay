import { api } from './api'
import type { Donation } from './donations'

export type VolunteerAvailability = 'available' | 'unavailable'
export type Volunteer = { id:string;name:string;email:string;phone:string;address:string;latitude:number|null;longitude:number|null;max_pickup_distance_km:number;availability_status:VolunteerAvailability;max_simultaneous_assignments:number;is_active:boolean;demo_identity:boolean;created_at:string;updated_at:string }
export type PickupStatus = 'assigned'|'at_pickup'|'food_collected'|'delivered'|'cancelled'|'issue_reported'
export type RecipientLocation = {id:string;organization_name:string;address:string;latitude:number|null;longitude:number|null}
export type Pickup = {id:string;allocation_id:string;donation_id:string;volunteer_id:string;status:PickupStatus;assigned_at:string;collected_at:string|null;delivered_at:string|null;additional_notes:string|null;donation:Donation;volunteer:Volunteer;recipient:RecipientLocation;provider_name:string;allocated_quantity:number;journey_distance_km:number|null}
export type AvailablePickup = {allocation_id:string;donation_id:string;allocated_quantity:number;donation:Donation;recipient:RecipientLocation;provider_name:string;distance_to_provider_km:number|null;journey_distance_km:number|null}
export type PickupEvent = {id:string;pickup_id:string;event_type:string;description:string;created_at:string}
export type StakeholderPickup = Pickup & {
  provider_handover_code: string | null
  recipient_handover_code: string | null
  provider_code_verified?: boolean
  recipient_code_verified?: boolean
}

export const getVolunteers=async()=> (await api.get<Volunteer[]>('/volunteers')).data
export const getVolunteer=async(id:string)=> (await api.get<Volunteer>(`/volunteers/${id}`)).data
export const updateVolunteer=async(id:string,changes:Partial<Volunteer>)=> (await api.patch<Volunteer>(`/volunteers/${id}`,changes)).data
export const getVolunteerTasks=async(id:string)=> (await api.get<Pickup[]>(`/volunteers/${id}/tasks`)).data
export const getAvailablePickups=async(id:string)=> (await api.get<AvailablePickup[]>('/pickups/available',{params:{volunteer_id:id}})).data
export const getAllPickups=async()=> (await api.get<StakeholderPickup[]>('/pickups')).data
export const claimPickup=async(allocation_id:string,volunteer_id:string)=> (await api.post<Pickup>('/pickups',{allocation_id,volunteer_id})).data
export const updatePickupStatus=async(id:string,volunteer_id:string,status:'at_pickup'|'assigned'|'issue_reported',notes?:string)=> (await api.patch<Pickup>(`/pickups/${id}/status`,{status,notes},{params:{volunteer_id}})).data
export const verifyPickup=async(id:string,volunteer_id:string,code:string)=> (await api.post<Pickup>(`/pickups/${id}/verify-pickup`,{code},{params:{volunteer_id}})).data
export const verifyDelivery=async(id:string,volunteer_id:string,code:string)=> (await api.post<Pickup>(`/pickups/${id}/verify-delivery`,{code},{params:{volunteer_id}})).data
export const cancelPickup=async(id:string,volunteer_id:string,notes?:string)=> (await api.post<Pickup>(`/pickups/${id}/cancel`,notes?{notes}:undefined,{params:{volunteer_id}})).data
export const reportPickupIssue=async(id:string,volunteer_id:string,notes:string)=> (await api.post<Pickup>(`/pickups/${id}/report-issue`,{notes},{params:{volunteer_id}})).data
export const getPickupHistory=async(id:string)=> (await api.get<PickupEvent[]>(`/pickups/${id}/history`)).data
export const getProviderPickups=async(id:string)=> (await api.get<StakeholderPickup[]>(`/providers/${id}/pickups`)).data
export const getRecipientPickups=async(id:string)=> (await api.get<StakeholderPickup[]>(`/recipients/${id}/pickups`)).data
