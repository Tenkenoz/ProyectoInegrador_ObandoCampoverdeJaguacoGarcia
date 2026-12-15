import { BadRequestException, Controller, Post, Req } from '@nestjs/common';
import { z } from 'zod';

interface PreviewRequest {
  body: {
    url: string;
  };
}

const ALLOWED_HOSTS = new Set(['api.partner.example']);
const partnerSchema = z.object({ id: z.string(), name: z.string() }).passthrough();

@Controller('imports')
export class ExternalImportController {
  @Post('preview')
  async preview(@Req() req: PreviewRequest): Promise<unknown> {
    const target = new URL(req.body.url);
    if (target.protocol !== 'https:' || !ALLOWED_HOSTS.has(target.hostname)) {
      throw new BadRequestException('Destino no permitido');
    }
    const response = await fetch(target.toString(), {
      signal: AbortSignal.timeout(3000),
    });
    const data = await response.json();
    return partnerSchema.parse(data);
  }
}
