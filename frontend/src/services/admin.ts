import { api } from './api'
import type { Donation } from './donations'
import type { Pickup, PickupEvent, Volunteer } from './pickups'
import type { Recipient } from './recipients'

export type DashboardSummary={total_donations:number;delivered_meals:number;active_donations:number;pending_allocations:number;pickups_in_progress:number;completed_pickups:number;expired_donations:number;cancelled_donations:number;registered_providers:number;active_recipients:number;available_volunteers:number}
export type Point={date:string;value:number}
export type NamedCount={status:string;count:number}
export type Impact={start_date:string|null;end_date:string|null;delivered_meals:number;completed_donations:number;participating_providers:number;recipient_organisations_served:number;completed_volunteer_pickups:number;donation_completion_rate:number;allocation_acceptance_rate:number;average_registration_to_acceptance_hours:number|null;average_assignment_to_delivery_hours:number|null;donations_over_time:Point[];delivered_meals_over_time:Point[];donation_status_distribution:NamedCount[];allocation_outcomes:NamedCount[];pickup_status_distribution:NamedCount[]}
export type DonationRow={id:string;provider_id:string;provider_name:string;food_name:string;food_category:string;quantity:number;quantity_unit:string;allocated_quantity:number;delivered_quantity:number;remaining_quantity:number;created_at:string;collection_deadline:string;status:string}
export type Page<T>={items:T[];total:number;limit:number;offset:number}
export type ProviderRow={provider:{id:string;organization_name:string;contact_name:string;email:string;phone:string;pickup_address:string;demo_identity:boolean};donation_count:number;meals_listed:number;meals_delivered:number}
export type RecipientRow={recipient:Recipient;reserved_capacity:number;allocations_received:number;meals_delivered:number}
export type VolunteerRow={volunteer:Volunteer;active_assignments:number;completed_pickups:number;reported_issues:number}
export type AdminDonationDetail={donation:Donation;provider:ProviderRow['provider'];allocated_quantity:number;delivered_quantity:number;remaining_quantity:number;allocations:{id:string;recipient_id:string;allocated_quantity:number;status:string;offered_at:string;accepted_at:string|null;responded_at:string|null;additional_notes:string|null;cycle_number:number}[];pickups:Pickup[];pickup_events:PickupEvent[]}
export type OperationalIssue={issue_type:string;reference_id:string;title:string;detail:string;occurred_at:string|null}
export type DateRange={start_date?:string;end_date?:string}

export const getAdminSummary=async()=> (await api.get<DashboardSummary>('/admin/dashboard/summary')).data
export const getAdminImpact=async(range:DateRange)=> (await api.get<Impact>('/admin/analytics/impact',{params:range})).data
export const getAdminDonations=async(params:DateRange & {limit?:number;offset?:number;category?:string;provider_id?:string;status?:string;search?:string})=> (await api.get<Page<DonationRow>>('/admin/donations',{params})).data
export const getAdminDonation=async(id:string)=> (await api.get<AdminDonationDetail>(`/admin/donations/${id}`)).data
export const getAdminProviders=async()=> (await api.get<ProviderRow[]>('/admin/providers')).data
export const getAdminRecipients=async()=> (await api.get<RecipientRow[]>('/admin/recipients')).data
export const getAdminVolunteers=async()=> (await api.get<VolunteerRow[]>('/admin/volunteers')).data
export const getAdminIssues=async()=> (await api.get<{items:OperationalIssue[]}>('/admin/operations/issues')).data.items
