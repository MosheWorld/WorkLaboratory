import 'reflect-metadata';
import { Module, ValidationPipe } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { DocumentBuilder, SwaggerModule } from '@nestjs/swagger';
import { DemoController } from './demo.controller';
import { DemoService } from './demo.service';
import { UmamiService } from './umami.service';

@Module({
  controllers: [DemoController],
  providers: [DemoService, UmamiService],
})
class AppModule {}

async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  app.useGlobalPipes(new ValidationPipe({ whitelist: true, forbidNonWhitelisted: true }));

  const config = new DocumentBuilder()
    .setTitle('UIMetric API')
    .setDescription('Run a NestJS endpoint and inspect the resulting Umami event.')
    .setVersion('1.0.0')
    .build();

  SwaggerModule.setup('swagger', app, () => SwaggerModule.createDocument(app, config), {
    raw: ['json'],
    swaggerOptions: {
      requestInterceptor: (request: { method?: string; headers: Record<string, string> }) => {
        if (request.method?.toUpperCase() === 'POST') {
          request.headers['X-Demo-Source'] = 'swagger';
        }
        return request;
      },
    },
  });

  await app.listen(4000, '0.0.0.0');
}

void bootstrap();
