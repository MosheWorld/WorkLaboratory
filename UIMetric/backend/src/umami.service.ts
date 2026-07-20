import { Injectable, Logger } from '@nestjs/common';

// Umami's collection endpoint expects a browser-compatible User-Agent.
const SERVER_USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

type UmamiEvent = {
  url: string;
  name: string;
  data: Record<string, string | number>;
};

@Injectable()
export class UmamiService {
  private readonly logger = new Logger(UmamiService.name);
  private readonly url = process.env.UMAMI_URL;
  private readonly website = process.env.UMAMI_WEBSITE_ID;

  async track(event: UmamiEvent, userAgent?: string): Promise<void> {
    if (!this.url || !this.website) return;

    try {
      const response = await fetch(new URL('/api/send', this.url), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'User-Agent': userAgent || SERVER_USER_AGENT },
        body: JSON.stringify({
          type: 'event',
          payload: { website: this.website, hostname: 'localhost', ...event },
        }),
        signal: AbortSignal.timeout(2500),
      });
      const receipt = await response.json();
      if (!response.ok || typeof receipt?.sessionId !== 'string') {
        this.logger.warn(`Umami did not confirm the event (HTTP ${response.status})`);
      }
    } catch {
      this.logger.warn('Could not send the event to Umami');
    }
  }
}
