<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Models\CountryAfrican as Country;
use App\Models\Sector;
use App\Services\Search\CompanySearchEngineService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;

class DirectoryController extends Controller
{
    private const BUSINESS_SEARCH_VIEW = 'raymoch_business_search_view';

    private const FILTER_COLUMNS = [
        'sector_id' => 'sector_id',
        'region_id' => 'region_id',
        'country_id' => 'co_main_ref_id',
        'state_id' => 'state_id',
        'city_id' => 'city_id',
        'industry_id' => 'industry_id',
    ];

    private const COMPANY_COLUMNS = [
        'id', 'CompanyName', 'sector_title', 'sector_id', 'industry_name', 'industry_id',
        'region_name', 'region_id', 'country_name', 'country_id', 'co_main_ref_id',
        'state_name', 'state_id', 'city_name', 'city_id', 'Stage', 'VerificationStatus',
        'CTI_Tier', 'CTI_Score', 'Logo',
    ];

    public function sectors(Request $request): JsonResponse
    {
        $items = Sector::query()
            ->orderBy('title')
            ->get(['id', 'icon', 'title', 'description']);

        return response()->json(['data' => $items]);
    }

    public function countries(Request $request): JsonResponse
    {
        $items = Country::query()
            ->orderBy('country_name')
            ->get(['id', 'country_code', 'country_name', 'flag_icon', 'countries_all_id']);

        return response()->json(['data' => $items]);
    }

    public function companies(Request $request): JsonResponse
    {
        $filters = $request->validate([
            'page' => ['sometimes', 'integer', 'min:1'],
            'per_page' => ['sometimes', 'integer', 'min:1', 'max:100'],
            'q' => ['nullable', 'string', 'max:255'],
            'sector_id' => ['nullable', 'integer', 'min:1'],
            'sector_ids' => ['nullable', 'string', 'max:1000', 'regex:/^\d+(,\d+)*$/'],
            'region_ids' => ['nullable', 'string', 'max:1000', 'regex:/^\d+(,\d+)*$/'],
            'country_ids' => ['nullable', 'string', 'max:1000', 'regex:/^\d+(,\d+)*$/'],
            'state_ids' => ['nullable', 'string', 'max:1000', 'regex:/^\d+(,\d+)*$/'],
            'city_ids' => ['nullable', 'string', 'max:1000', 'regex:/^\d+(,\d+)*$/'],
            'industry_ids' => ['nullable', 'string', 'max:1000', 'regex:/^\d+(,\d+)*$/'],
            'region_id' => ['nullable', 'integer', 'min:1'],
            'country_id' => ['nullable', 'integer', 'min:1'],
            'state_id' => ['nullable', 'integer', 'min:1'],
            'city_id' => ['nullable', 'integer', 'min:1'],
            'industry_id' => ['nullable', 'integer', 'min:1'],
            'verification_status' => ['nullable', 'string', 'max:100'],
        ]);

        $query = DB::table(self::BUSINESS_SEARCH_VIEW);

        $collectionFilters = [
            'region_ids' => 'region_id',
            'country_ids' => 'co_main_ref_id',
            'state_ids' => 'state_id',
            'city_ids' => 'city_id',
            'sector_ids' => 'sector_id',
            'industry_ids' => 'industry_id',
        ];

        foreach ($collectionFilters as $parameter => $column) {
            if (! $request->filled($parameter)) {
                continue;
            }

            $ids = collect(explode(',', $filters[$parameter]))
                ->map(fn ($id) => (int) $id)
                ->unique()
                ->values()
                ->all();
            $query->whereIn($column, $ids);
        }

        foreach (self::FILTER_COLUMNS as $parameter => $column) {
            if ($request->filled($parameter) && ! $request->filled(str_replace('_id', '_ids', $parameter))) {
                $query->where($column, $filters[$parameter]);
            }
        }

        if ($request->filled('verification_status')) {
            $status = strtolower(trim($filters['verification_status']));
            $status = in_array($status, ['1', 'true', 'on'], true)
                ? 'verified'
                : $status;

            $query->whereRaw('LOWER(TRIM(VerificationStatus)) = ?', [$status]);
        }

        CompanySearchEngineService::applyKeyword($query, trim($filters['q'] ?? ''));

        $view = self::BUSINESS_SEARCH_VIEW;
        $companies = $query
            ->select(array_map(fn (string $column): string => "$view.$column", self::COMPANY_COLUMNS))
            ->leftJoin('stages as company_stage', "$view.Stage", '=', 'company_stage.id')
            ->addSelect('company_stage.name as stage_name')
            ->orderBy("$view.CompanyName")
            ->orderBy("$view.id")
            ->paginate($filters['per_page'] ?? 20)
            ->withQueryString();

        return response()->json(['data' => $companies]);
    }
}
