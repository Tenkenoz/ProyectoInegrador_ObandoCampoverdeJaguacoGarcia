import { Controller, Post, Req } from '@nestjs/common';

interface PreviewRequest {
  body: {
    url: string;
  };
}

@Controller('imports')
export class ExternalImportController {
  @Post('preview')
  async preview(@Req() req: PreviewRequest): Promise<unknown> {
    const response = await fetch(req.body.url);
    return response.json();
  }
}
