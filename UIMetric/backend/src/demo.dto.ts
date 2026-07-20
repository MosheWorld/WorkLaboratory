import { ApiProperty } from '@nestjs/swagger';
import { IsInt, Max, Min } from 'class-validator';

export const DEMO_API_PATH = '/api/demo';
export const STRINGS_ROUTE = 'strings';
export const GENERATED_EVENT = 'api-string-generated';
export const MIN_LENGTH = 4;
export const MAX_LENGTH = 32;
export const EVENT_LIMIT = 20;
export const SOURCES = ['ui', 'swagger', 'api'] as const;

export type Source = (typeof SOURCES)[number];

export class GenerateStringDto {
  @ApiProperty({ type: 'integer', minimum: MIN_LENGTH, maximum: MAX_LENGTH, example: 10 })
  @IsInt()
  @Min(MIN_LENGTH)
  @Max(MAX_LENGTH)
  length!: number;
}

export class DemoEventDto {
  @ApiProperty({ format: 'uuid' })
  id!: string;

  @ApiProperty({ example: GENERATED_EVENT })
  name!: typeof GENERATED_EVENT;

  @ApiProperty({ enum: SOURCES, example: 'swagger' })
  source!: Source;

  @ApiProperty({ type: 'integer', example: 10 })
  length!: number;

  @ApiProperty({ format: 'date-time' })
  createdAt!: string;
}

export class GeneratedStringDto {
  @ApiProperty({ example: 'b7f1g5m3q8' })
  value!: string;
}

export class HealthDto {
  @ApiProperty({ example: 'ok' })
  status!: string;
}
