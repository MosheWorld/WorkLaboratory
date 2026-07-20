import { Body, Controller, Get, Header, Post, Req } from '@nestjs/common';
import { ApiBadRequestResponse, ApiCreatedResponse, ApiOkResponse, ApiOperation, ApiTags } from '@nestjs/swagger';
import type { IncomingMessage } from 'node:http';
import {
  DEMO_API_PATH,
  DemoEventDto,
  EVENT_LIMIT,
  GENERATED_EVENT,
  GeneratedStringDto,
  GenerateStringDto,
  HealthDto,
  MAX_LENGTH,
  MIN_LENGTH,
  STRINGS_ROUTE,
} from './demo.dto';
import { DemoService } from './demo.service';

@ApiTags('API demo')
@Controller(DEMO_API_PATH)
export class DemoController {
  constructor(private readonly demo: DemoService) {}

  @Post(STRINGS_ROUTE)
  @ApiOperation({
    summary: 'Generate a random string on the server',
    description: `Tracks an ${GENERATED_EVENT} event in the background. A DNT header of 1 skips tracking and recent activity.`,
  })
  @ApiCreatedResponse({ type: GeneratedStringDto })
  @ApiBadRequestResponse({ description: `Length must be a JSON integer between ${MIN_LENGTH} and ${MAX_LENGTH}.` })
  generate(
    @Body() body: GenerateStringDto,
    @Req() { headers }: IncomingMessage,
  ): GeneratedStringDto {
    const source = headers['x-demo-source'];
    return this.demo.generate(body.length, {
      source: source === 'ui' || source === 'swagger' ? source : 'api',
      doNotTrack: headers.dnt === '1',
      userAgent: headers['user-agent'],
    });
  }

  @Get('events')
  @Header('Cache-Control', 'no-store')
  @ApiOperation({
    summary: 'List recent generation events from all callers',
    description: `Returns up to ${EVENT_LIMIT} events, most recently recorded first. This in-memory history resets when the backend restarts.`,
  })
  @ApiOkResponse({ type: [DemoEventDto] })
  events(): DemoEventDto[] {
    return this.demo.recentEvents();
  }

  @Get('health')
  @ApiOperation({ summary: 'Check whether the NestJS API is up' })
  @ApiOkResponse({ type: HealthDto })
  health(): HealthDto {
    return { status: 'ok' };
  }
}
