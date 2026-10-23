import { Pipe, PipeTransform } from '@angular/core';

/** Secondes → « 12 min » ou « 1 h 05 ». */
@Pipe({ name: 'duration' })
export class DurationPipe implements PipeTransform {
  transform(seconds: number | null | undefined): string {
    const total = Math.max(0, Math.round(seconds ?? 0));
    const h = Math.floor(total / 3600);
    const m = Math.round((total % 3600) / 60);
    if (h > 0) {
      return `${h} h ${String(m).padStart(2, '0')}`;
    }
    return `${m} min`;
  }
}
