<?php

use App\Http\Controllers\AllCompaniesController;
use App\Http\Controllers\Api\AIBusinessSearchController;
use App\Http\Controllers\Api\ApplicantInfoController;
use App\Http\Controllers\Api\BusinessCountController;
use App\Http\Controllers\Api\CompanySearchFilterResolveController;
use App\Http\Controllers\Api\CompanySearchLogController;
use App\Http\Controllers\Api\CountryCodeController;
use App\Http\Controllers\Api\DirectoryController;
use App\Http\Controllers\Api\ExploreTooltipController;
use App\Http\Controllers\Api\MainSearchEngineController;
use App\Http\Controllers\Api\RaymochHelpAssistantController;
use App\Http\Controllers\Api\RaymochInformationProviderController;
use App\Http\Controllers\Api\Readcompanyinformationcontroller;
use App\Http\Controllers\Api\SearchChartController;
use App\Http\Controllers\Api\SearchFilterController;
use App\Http\Controllers\Api\SubscriptionController;
use App\Http\Controllers\Api\UpdateRequestController;
use App\Http\Controllers\Api\VerificationAssistantController;
use App\Http\Controllers\Api\VerificationController;
use App\Http\Controllers\Api\VerificationOptionsController;
use App\Http\Controllers\CompanyDetailController;
use App\Http\Controllers\CompanyReactionController;
use App\Http\Controllers\SearchVisualController;
use App\Http\Controllers\ServiceController;
use App\Http\Controllers\TrialRequestController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::middleware('web')->prefix('matching')->group(function (): void {
    $controller = \App\Http\Controllers\Api\MatchingEngineController::class;

    Route::get('{path}', $controller)->where(
        'path',
        '(?:reference-data|profile-options|access|applications/business/(?:draft|current)|applications/[0-9]+/(?:matches|professional-business-matches|investor-matches|founder-matches))'
    );

    Route::post('{path}', $controller)->where(
        'path',
        'applications/(?:business(?:/draft|/find-investor)?|investor|founder)'
    );
});

Route::middleware('auth::sanctum')->get('/me', function (Request $request) {
    $u = $request->user();

    return response()->json([
        'ok' => true,
        'user' => [
            'id' => $u->id,
            'name' => $u->name,
            'display_name' => $u->display_name,
            'email' => $u->email,
            'type_of_account' => $u->type_of_account,
            'trial_ends_at' => $u->trial_ends_at,
        ],
    ]);
});

Route::post('/company-search-logs', [CompanySearchLogController::class, 'store']);

$base = rtrim(config('services.express.url'), '/'); // set in config/services.php
Route::get('/ping', fn() => response()->json(['ok' => true]));
Route::get('/companies', [AllCompaniesController::class, 'index']);

// Receive “Request Update / Claim” form posts
Route::post('/company-update-request', [UpdateRequestController::class, 'store'])->name('api.company.update-request');



Route::middleware('throttle:10,1')->group(function (): void {
    Route::post('/trial-requests', [TrialRequestController::class, 'store'])->name('api.trial-requests.store');
    Route::post('/trial-requests/check', [TrialRequestController::class, 'checkExisting'])->name('api.trial-requests.check');
});



Route::get('/business-sectors', [DirectoryController::class, 'sectors']);
Route::get('/business-count', BusinessCountController::class)->name('api.business-count');
Route::get('/countries', [DirectoryController::class, 'countries']);
Route::get('/companies', [DirectoryController::class, 'companies']);


Route::get('/country-codes', [CountryCodeController::class, 'index']);

// JSON API routes
Route::get('/api/companies', [AllCompaniesController::class, 'index'])
    ->name('api.companies.index');

Route::get('/api/companies/{id}', [AllCompaniesController::class, 'show'])
    ->name('api.companies.show');

Route::get('/services/options', [ServiceController::class, 'options']);
Route::post('/help/information', RaymochInformationProviderController::class);

Route::get('/regions', [SearchFilterController::class, 'regions']);
Route::get('/countries-africans', [SearchFilterController::class, 'countries']);
Route::get('/country-region', [SearchFilterController::class, 'countryRegion']);
Route::get('/states-all', [SearchFilterController::class, 'states']);
Route::get('/cities-all', [SearchFilterController::class, 'cities']);
Route::get('/sectors', [SearchFilterController::class, 'sectors']);
Route::get('/industries', [SearchFilterController::class, 'industries']);

Route::prefix('business-search')->controller(AIBusinessSearchController::class)->group(function () {
    Route::get('/get-regions', 'getRegions');
    Route::post('/get-countries', 'getCountries')->middleware('throttle:20,1');
    Route::post('/get-states', 'getStates')->middleware('throttle:20,1');
    Route::post('/get-cities', 'getCities')->middleware('throttle:20,1');
    // Sectors support multiple selections in the React modal.
    Route::get('/get-sectors', 'getSectors');
    Route::post('/get-industries', 'getIndustries');
    // The prefix already supplies /business-search.
    Route::post('/companies', '__invoke')->middleware('throttle:20,1');
    Route::get('/companies/{searchId}', 'searchStatus')
        ->middleware(['throttle:120,1'])
        ->name('business-search.companies.status');
})->middleware('auth');

Route::post('/business-search/validate', [AIBusinessSearchController::class, 'validateSearch'])->middleware('throttle:20,1');

Route::get('/companies/resolve-search-filters', [CompanySearchFilterResolveController::class, 'resolve']);

Route::get('/explore-card-stats', [ExploreTooltipController::class, 'show']);

Route::prefix('companies/{company}')->group(function () {
    Route::get('/overview', [CompanyDetailController::class, 'overview']);
    Route::get('/financials', [CompanyDetailController::class, 'financials']);
    Route::get('/team', [CompanyDetailController::class, 'team']);
    Route::get('/gallery', [CompanyDetailController::class, 'gallery']);
    Route::get('/documents', [CompanyDetailController::class, 'documents']);
    Route::get('/contact', [CompanyDetailController::class, 'contact']);
    Route::get('/location', [CompanyDetailController::class, 'location']); // 👈 NEW
    Route::post('/reactions', [CompanyReactionController::class, 'storeReaction']);
});

Route::middleware('auth')->get('/subscription/access', [SubscriptionController::class, 'access']);

Route::prefix('main-search-engine')->group(function (): void {
    Route::post('/start', [MainSearchEngineController::class, 'start']);
    Route::post('/run/{token}', [MainSearchEngineController::class, 'run']);
    Route::post('/stop/{token}', [MainSearchEngineController::class, 'stop']);
    Route::get('/status/{token}', [MainSearchEngineController::class, 'status']);
    Route::get('/results/{token}', [MainSearchEngineController::class, 'results']);
    Route::post(
        '/main-search/{token}/stop',
        [MainSearchEngineController::class, 'stop']
    );
});
Route::get(
    '/main-search/{token}/chart',
    [SearchChartController::class, 'show']
)->middleware(['throttle:30,1']);

Route::prefix('verification/options')->group(function () {
    Route::get('/', [VerificationOptionsController::class, 'index']);
    Route::get('/industries', [VerificationOptionsController::class, 'industries']);
    Route::get('/countries', [VerificationOptionsController::class, 'countries']);
    Route::get('/states', [VerificationOptionsController::class, 'states']);
    Route::get('/cities', [VerificationOptionsController::class, 'cities']);
    Route::get('/countries_all', [VerificationOptionsController::class, 'countriesAll']);
    Route::get('/currencies', [VerificationOptionsController::class, 'currencies']);
});

Route::post('/verification/assistant', VerificationAssistantController::class)
    ->middleware('throttle:20,1');

Route::post('/help/assistant', RaymochHelpAssistantController::class)
    ->middleware('throttle:20,1');

Route::post('verification/assistant_business_description', [VerificationAssistantController::class, 'businessDescription'])
    ->middleware('throttle:20,1');

Route::post('/verification', [VerificationController::class, 'store'])
    ->middleware('throttle:5,1');

Route::post('/search-visuals', [SearchVisualController::class, 'generate'])
    ->middleware('throttle:20,1');

Route::post(
    '/verification/generate_business_description',
    [VerificationAssistantController::class, 'generate_business_description']
)->middleware('throttle:20,1');

Route::post(
    '/verification/generate_product_suggestions',
    [VerificationAssistantController::class, 'generate_product_suggestions']
)->middleware('throttle:20,1');

Route::post(
    '/verification/review_document',
    [VerificationAssistantController::class, 'review_document']
)->middleware('throttle:20,1');

// Route::middleware('auth')->get('/grab_applicants_info', [ApplicantInfoController::class, 'grabApplicantsInfo'])->name('grab_applicants_info');

Route::middleware(['web', 'auth'])
    ->get(
        '/grab_applicants_info',
        [ApplicantInfoController::class, 'grabApplicantsInfo']
    )
    ->name('grab_applicants_info');

Route::middleware(['web', 'auth'])->group(function (): void {
    Route::get('/company-information', [Readcompanyinformationcontroller::class, 'index'])
        ->name('company-information.index');

    Route::get('/company-information/{id}', [Readcompanyinformationcontroller::class, 'show'])
        ->whereNumber('id')
        ->name('company-information.show');
});

Route::middleware(['web', 'auth'])->group(function (): void {
    Route::get('/company-information/parent-company', [Readcompanyinformationcontroller::class, 'is_parent_company'])
        ->name('company-information.is_parent_company');
});
