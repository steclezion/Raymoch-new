<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

class MatchingEngineController extends Controller
{
    public function __invoke(Request $request, string $path)
    {
        $isPublic = $request->isMethod('GET') && $path === 'reference-data';

        if (! $isPublic && ! $request->user()) {
            return response()->json(['detail' => 'Sign in to Raymoch to continue.'], 401);
        }

        $token = config('matching.token');
        if (! is_string($token) || $token === '') {
            return response()->json(['detail' => 'Matching service is not configured.'], 503);
        }

        $client = Http::acceptJson()
            ->withoutRedirecting()
            ->connectTimeout(5)
            ->timeout(120)
            ->withHeaders([
                'X-Matching-Token' => $token,
                'X-Matching-User-Id' => (string) $request->user()?->getAuthIdentifier(),
            ]);

        $url = rtrim(config('matching.url'), '/').'/api/matching/'.$path;

        try {
            $upstream = $request->isMethod('GET')
                ? $client->get($url, $request->query())
                : $client->post($url, $request->json()->all());
        } catch (ConnectionException $exception) {
            report($exception);

            return response()->json(['detail' => 'Matching service is temporarily unavailable.'], 502);
        }

        if (! str_contains((string) $upstream->header('Content-Type'), 'application/json')) {
            return response()->json(['detail' => 'Matching service returned an unexpected response.'], 502);
        }

        return response($upstream->body(), $upstream->status(), [
            'Content-Type' => 'application/json',
            'Cache-Control' => 'no-store',
        ]);
    }
}
