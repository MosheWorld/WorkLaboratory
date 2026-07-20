import { Injectable } from '@nestjs/common';
import { randomInt, randomUUID } from 'node:crypto';
import {
  DEMO_API_PATH,
  type DemoEventDto,
  EVENT_LIMIT,
  GENERATED_EVENT,
  type GeneratedStringDto,
  type Source,
  STRINGS_ROUTE,
} from './demo.dto';
import { UmamiService } from './umami.service';

const ALPHABET = 'abcdefghijklmnopqrstuvwxyz0123456789';

type RequestContext = { source: Source; doNotTrack: boolean; userAgent?: string };

@Injectable()
export class DemoService {
  private readonly events: DemoEventDto[] = [];

  constructor(private readonly umami: UmamiService) {}

  recentEvents(): DemoEventDto[] {
    return this.events.slice();
  }

  generate(length: number, { source, doNotTrack, userAgent }: RequestContext): GeneratedStringDto {
    const value = Array.from({ length }, () => ALPHABET[randomInt(ALPHABET.length)]).join('');
    if (!doNotTrack) {
      this.events.unshift({
        id: randomUUID(),
        name: GENERATED_EVENT,
        source,
        length,
        createdAt: new Date().toISOString(),
      });
      if (this.events.length > EVENT_LIMIT) this.events.pop();
      void this.umami.track({
        url: `${DEMO_API_PATH}/${STRINGS_ROUTE}`,
        name: GENERATED_EVENT,
        data: { source, length },
      }, source === 'api' ? undefined : userAgent);
    }

    return { value };
  }
}
