import { format, parseISO } from 'date-fns';

function toDate(value: string | Date): Date {
  return typeof value === 'string' ? parseISO(value) : value;
}

export function formatDate(value: string | Date): string {
  return format(toDate(value), 'dd/MM/yyyy');
}

export function formatDateTime(value: string | Date): string {
  return format(toDate(value), 'dd/MM/yyyy HH:mm');
}
