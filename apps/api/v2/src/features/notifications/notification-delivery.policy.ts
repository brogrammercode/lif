export const notificationSounds: Readonly<Partial<Record<string, string>>> = {
  RIDE_CANCELLED: 'ride_cancelled',
  RIDER_DRIVER_ARRIVED: 'arrival_granted',
  RIDER_DRIVER_FOUND: 'driver_found_request',
  DRIVER_RIDE_REQUEST: 'driver_found_request',
  DRIVER_RIDE_GRANTED: 'ride_start_granted',
  RIDER_RIDE_STARTED: 'ride_start_granted',
  RIDE_PAYMENT_DONE: 'payment_done',
};

export function notificationChannel(sound?: string) {
  return sound ? `${sound}_v1` : 'account_updates_v1';
}
