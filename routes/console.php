<?php

use Illuminate\Foundation\Inspiring;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Schedule;
use Symfony\Component\Process\Process;

Artisan::command('inspire', function () {
    $this->comment(Inspiring::quote());
})->purpose('Display an inspiring quote');

Schedule::command('trial-users:purge-expired')->everyFiveSeconds()->withoutOverlapping();

Artisan::command('matching:serve {--setup : Install or update Python dependencies} {--setup-only : Install dependencies and exit}', function (): int {
    $runtime = resource_path('js/components/services/matching-api');
    $venv = storage_path('app/matching-venv');
    $python = $venv.(PHP_OS_FAMILY === 'Windows' ? '/Scripts/python.exe' : '/bin/python');
    $systemPython = PHP_OS_FAMILY === 'Windows' ? 'python' : 'python3';
    $run = function (array $arguments, array $environment = []) use ($runtime): int {
        $process = new Process($arguments, $runtime, $environment);
        $process->setTimeout(null);

        return $process->run(fn ($type, $output) => $this->output->write($output));
    };

    $newEnvironment = ! is_file($python);
    if ($newEnvironment && $run([$systemPython, '-m', 'venv', $venv]) !== 0) {
        return 1;
    }

    if (($newEnvironment || $this->option('setup') || $this->option('setup-only'))
        && $run([$python, '-m', 'pip', 'install', '-r', 'requirements.txt']) !== 0) {
        return 1;
    }

    if ($this->option('setup-only')) {
        return 0;
    }

    $database = config('database.connections.'.config('database.default'));
    $url = parse_url(config('matching.url'));
    if (($database['driver'] ?? null) !== 'mysql' || ! config('matching.token')) {
        $this->error('Matching Engine requires a MySQL connection and an application key or matching gateway token.');

        return 1;
    }

    if (($url['scheme'] ?? null) !== 'http' || ($url['host'] ?? null) !== '127.0.0.1') {
        $this->error('The local Matching Engine runner requires an HTTP URL on 127.0.0.1.');

        return 1;
    }

    return $run([$python, '-m', 'uvicorn', 'app:app', '--host', '127.0.0.1', '--port', (string) ($url['port'] ?? 80)], [
        'MATCHING_LARAVEL_TOKEN' => config('matching.token'),
        'MYSQL_HOST' => (string) $database['host'],
        'MYSQL_PORT' => (string) $database['port'],
        'MYSQL_USER' => (string) $database['username'],
        'MYSQL_PASSWORD' => (string) $database['password'],
        'MYSQL_DATABASE' => (string) $database['database'],
        'PYTHONDONTWRITEBYTECODE' => '1',
    ]);
})->purpose('Install and run the local FastAPI matching engine');
