<?php

namespace App\Services;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;

class AiAnswers
{
    /** Return the answer, or null when the AI service cannot help now. */
    public function answer(string $question): ?string
    {
        try {
            $response = Http::baseUrl(config('services.ai.url'))
                ->withToken(config('services.ai.token'))
                ->acceptJson()
                ->connectTimeout(3)
                ->timeout(28)
                ->post('/v1/answers', ['question' => $question]);
        } catch (ConnectionException) {
            Log::warning('AI service is unreachable or too slow');

            return null;
        }

        if ($response->failed()) {
            Log::warning('AI service failed', ['status' => $response->status()]);

            return null;
        }

        $answer = $response->json('answer');

        return is_string($answer) && trim($answer) !== '' ? $answer : null;
    }
}
