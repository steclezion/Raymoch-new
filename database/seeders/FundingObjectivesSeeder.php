<?php

namespace Database\Seeders;

use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\DB;

class FundingObjectivesSeeder extends Seeder
{
    /**
     * Run the database seeds.
     */
    public function run(): void
    {
        $timestamp = '2026-09-13 23:35:56';
        $objectives = [
            1 => ['EXPANSION', 'Expansion', 'Capital supporting expansion of an existing Business or operating footprint.'],
            2 => ['MARKET_ENTRY', 'Market Entry', 'Capital supporting entry into a new geographic or commercial market.'],
            3 => ['CAPACITY_GROWTH', 'Capacity Growth', 'Capital supporting increased production, operating, service, or delivery capacity.'],
            4 => ['PROJECT_DEVELOPMENT', 'Project Development', 'Capital supporting development of a specific project, asset, product, or initiative.'],
            5 => ['WORKING_CAPITAL', 'Working Capital', 'Capital supporting operating liquidity or working-capital requirements.'],
            6 => ['ACQUISITION', 'Acquisition', 'Capital supporting acquisition-related transactions.'],
            7 => ['RESEARCH_AND_DEVELOPMENT', 'Research and Development', 'Capital supporting research, development, innovation, or product-development activity.'],
        ];

        DB::transaction(function () use ($objectives, $timestamp): void {
            foreach ($objectives as $id => [$code, $name, $description]) {
                $existing = DB::table('funding_objectives')
                    ->where('id', $id)
                    ->orWhere('code', $code)
                    ->lockForUpdate()
                    ->get();

                foreach ($existing as $row) {
                    if ((int) $row->id !== $id || $row->code !== $code) {
                        throw new \RuntimeException("Funding objective ID or code conflict for {$code} (ID {$id}).");
                    }
                }

                DB::table('funding_objectives')->updateOrInsert(
                    ['id' => $id, 'code' => $code],
                    [
                        'name' => $name,
                        'description' => $description,
                        'taxonomy_version' => 'funding-objective-v1',
                        'is_active' => true,
                        'created_at' => $timestamp,
                        'updated_at' => $timestamp,
                    ],
                );
            }
        });
    }
}
