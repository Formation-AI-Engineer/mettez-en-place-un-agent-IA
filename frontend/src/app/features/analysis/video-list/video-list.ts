import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';

import { Video } from '../../../core/models/analysis';
import { DurationPipe } from '../../../shared/pipes/duration';

/**
 * Vidéos YouTube : miniatures, et un seul lecteur intégré à la fois (celui qu'on a cliqué).
 * L'URL d'intégration vient de l'API ; elle doit passer par le DomSanitizer pour aller dans une iframe.
 */
@Component({
  selector: 'app-video-list',
  imports: [DecimalPipe, DurationPipe],
  templateUrl: './video-list.html',
  styleUrl: './video-list.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class VideoList {
  readonly videos = input.required<Video[]>();

  private readonly sanitizer = inject(DomSanitizer);
  protected readonly selectedId = signal<string | null>(null);

  protected readonly selectedUrl = computed<SafeResourceUrl | null>(() => {
    const video = this.videos().find((v) => v.video_id === this.selectedId());
    return video ? this.sanitizer.bypassSecurityTrustResourceUrl(video.embed_url) : null;
  });

  protected select(video: Video): void {
    this.selectedId.set(this.selectedId() === video.video_id ? null : video.video_id);
  }
}
