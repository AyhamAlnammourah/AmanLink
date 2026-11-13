<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\HomeController;
use App\Http\Controllers\ScanController;
use App\Http\Controllers\Auth\SocialiteController;
use App\Http\Controllers\LegalController;
use App\Http\Controllers\{EvaluationLabController,ScanFeedbackController};

/*
|--------------------------------------------------------------------------
| Web Routes - AmanLink
|--------------------------------------------------------------------------
*/

// --- Public routes ---
Route::post('/language',[\App\Http\Controllers\ExperienceController::class,'language'])->middleware('throttle:30,1')->name('language');
Route::get('/', [HomeController::class, 'index'])->name('home');
Route::middleware('auth')->group(function(){
 Route::get('/scan/auto',[\App\Http\Controllers\UniversalScanController::class,'index'])->name('smart.index');
 Route::post('/scan/auto/detect',[\App\Http\Controllers\UniversalScanController::class,'detect'])->middleware('throttle:ocr')->name('smart.detect');
 Route::post('/scan/auto',[\App\Http\Controllers\UniversalScanController::class,'run'])->middleware(['throttle:scans','scan.quota'])->name('smart.run');
});
Route::middleware('auth')->group(function(){
 Route::get('/scan/redirects',[\App\Http\Controllers\RedirectAnalysisController::class,'index'])->name('redirects.index');
 Route::post('/scan/redirects',[\App\Http\Controllers\RedirectAnalysisController::class,'analyze'])->middleware('throttle:10,1,redirect-analysis')->name('redirects.analyze');
});
Route::middleware('auth')->group(function(){
 Route::post('/feedback',[ScanFeedbackController::class,'store'])->middleware('throttle:10,1,feedback-submit')->name('feedback.store');
 Route::get('/profile/feedback',[ScanFeedbackController::class,'mine'])->name('feedback.mine');
 Route::delete('/profile/feedback/{feedback}',[ScanFeedbackController::class,'destroy'])->whereNumber('feedback')->name('feedback.destroy');
});
Route::middleware(['auth','admin','throttle:admin'])->prefix('admin/evaluation')->group(function(){
 Route::get('/dataset-v2.csv',[EvaluationLabController::class,'template'])->name('evaluation.v2.template');
 Route::post('/v2',[EvaluationLabController::class,'run'])->middleware('throttle:3,1,evaluation-v2')->name('evaluation.v2.run');
 Route::get('/feedback',[ScanFeedbackController::class,'admin'])->middleware('data.reauth')->name('feedback.admin');
 Route::get('/feedback.csv',[ScanFeedbackController::class,'export'])->middleware('data.reauth')->name('feedback.export');
 Route::put('/feedback/{feedback}',[ScanFeedbackController::class,'review'])->whereNumber('feedback')->middleware('data.reauth')->name('feedback.review');
});
Route::middleware('auth')->group(function(){
    Route::get('/account/data',[\App\Http\Controllers\AccountDataController::class,'index'])->name('account.data');
    Route::post('/account/reauthenticate',[\App\Http\Controllers\AccountDataController::class,'reauthenticate'])->middleware('throttle:5,10')->name('account.reauthenticate');
    Route::post('/account/consents/password-range',[\App\Http\Controllers\AccountDataController::class,'passwordConsent'])->middleware('throttle:20,1')->name('account.password-consent');
    Route::get('/account/data/download',[\App\Http\Controllers\AccountDataController::class,'download'])->middleware(['data.reauth','throttle:5,10'])->name('account.download');
});
Route::post('/legal/requests/{kind}',[LegalController::class,'submit'])->whereIn('kind',['contact','rights'])->middleware('throttle:3,10')->name('legal.submit');
Route::post('/legal/accept',[LegalController::class,'accept'])->middleware(['auth','throttle:10,1'])->name('legal.accept');
Route::post('/legal/withdraw',[LegalController::class,'withdraw'])->middleware(['auth','throttle:10,1'])->name('legal.withdraw');
Route::get('/admin/legal',[LegalController::class,'inbox'])->middleware(['auth','admin'])->name('legal.inbox');
Route::put('/admin/legal/{ticket}',[LegalController::class,'update'])->whereNumber('ticket')->middleware(['auth','admin','throttle:20,1'])->name('legal.update');
Route::get('/{page}',[LegalController::class,'show'])->whereIn('page',\App\Services\Web\LegalDesk::PAGES)->name('legal.page');
Route::get('/directory',[\App\Http\Controllers\DirectoryController::class,'index'])->name('directory.index');
Route::get('/call',[\App\Http\Controllers\CallController::class,'index'])->name('call.index');
Route::post('/call',[\App\Http\Controllers\CallController::class,'analyze'])->middleware('throttle:15,1')->name('call.analyze');
Route::post('/directory/{entity}/report',[\App\Http\Controllers\DirectoryController::class,'report'])->whereNumber('entity')->middleware('throttle:3,10')->name('directory.report');

// --- Auth routes (OAuth via Socialite) ---
Route::prefix('auth')->group(function () {
    Route::get('google', [SocialiteController::class, 'redirectToGoogle'])->middleware('throttle:oauth')->name('auth.google');
    Route::get('google/callback', [SocialiteController::class, 'handleGoogleCallback'])->middleware('throttle:oauth');
    Route::get('facebook', [SocialiteController::class, 'redirectToFacebook'])->middleware('throttle:oauth')->name('auth.facebook');
    Route::get('facebook/callback', [SocialiteController::class, 'handleFacebookCallback'])->middleware('throttle:oauth');
    Route::post('logout', [SocialiteController::class, 'logout'])->name('auth.logout');
});

// --- Local development helper (DISABLED in production) ---
// Lets you test the scanning features while Google/Facebook OAuth is being configured.
if (app()->environment('local') && config('app.debug')) {
    Route::post('auth/dev-login', [SocialiteController::class, 'devLogin'])->name('auth.dev-login');
}

// --- Scan routes (require auth) ---
Route::middleware(['auth', 'throttle:scans', 'scan.quota'])->group(function () {
    Route::get('/scan', [ScanController::class, 'index'])->name('scan.index');

    // Individual scan pages
    Route::get('/scan/link', [ScanController::class, 'showLink'])->name('scan.link');
    Route::post('/scan/link', [ScanController::class, 'scanLink']);

    Route::get('/scan/file', [ScanController::class, 'showFile'])->name('scan.file');
    Route::post('/scan/file', [ScanController::class, 'scanFile']);

    Route::get('/scan/sms', [ScanController::class, 'showSms'])->name('scan.sms');
    Route::post('/scan/sms', [ScanController::class, 'scanSms']);

    Route::get('/scan/qr', [ScanController::class, 'showQr'])->name('scan.qr');
    Route::post('/scan/qr', [ScanController::class, 'scanQr']);
    Route::post('/scan/qr/decoded', [ScanController::class, 'decodedQr']);

    Route::get('/scan/domain', [ScanController::class, 'showDomain'])->name('scan.domain');
    Route::post('/scan/domain', [ScanController::class, 'scanDomain']);

    Route::get('/scan/email', [ScanController::class, 'showEmail'])->name('scan.email');
    Route::post('/scan/email', [ScanController::class, 'scanEmail']);

    Route::get('/scan/breach', [ScanController::class, 'showBreach'])->name('scan.breach');
    Route::post('/scan/breach', [ScanController::class, 'scanBreach']);

    // Scan history
    Route::get('/history', [\App\Http\Controllers\ProfileController::class, 'index'])->name('scan.history');
});

Route::middleware(['auth', 'admin', 'throttle:admin'])->prefix('admin')->group(function () {
    Route::get('/directory',[\App\Http\Controllers\DirectoryAdminController::class,'index'])->name('directory.admin');
    Route::get('/directory/create',[\App\Http\Controllers\DirectoryAdminController::class,'create'])->name('directory.admin.create');
    Route::post('/directory',[\App\Http\Controllers\DirectoryAdminController::class,'store'])->name('directory.admin.store');
    Route::get('/directory/{entity}',[\App\Http\Controllers\DirectoryAdminController::class,'edit'])->whereNumber('entity')->name('directory.admin.edit');
    Route::put('/directory/{entity}',[\App\Http\Controllers\DirectoryAdminController::class,'update'])->whereNumber('entity')->name('directory.admin.update');
    Route::delete('/directory/{entity}',[\App\Http\Controllers\DirectoryAdminController::class,'destroy'])->whereNumber('entity')->name('directory.admin.destroy');
    Route::post('/directory/{entity}/verify',[\App\Http\Controllers\DirectoryAdminController::class,'verify'])->whereNumber('entity')->name('directory.admin.verify');
    Route::post('/directory/{entity}/records/{kind}',[\App\Http\Controllers\DirectoryAdminController::class,'child'])->whereNumber('entity')->whereIn('kind',['domains','phones','channels','notes'])->name('directory.admin.child');
    Route::delete('/directory/{entity}/records/{kind}/{row}',[\App\Http\Controllers\DirectoryAdminController::class,'deleteChild'])->whereNumber(['entity','row'])->whereIn('kind',['domains','phones','channels','notes'])->name('directory.admin.child.delete');
    Route::put('/directory/reports/{report}/resolve',[\App\Http\Controllers\DirectoryAdminController::class,'resolve'])->whereNumber('report')->name('directory.admin.report.resolve');
    Route::get('/reports', [\App\Http\Controllers\SafetyController::class, 'reports'])->name('reports.moderation');
    Route::put('/reports/{report}', [\App\Http\Controllers\SafetyController::class, 'moderate'])->whereNumber('report')->name('reports.moderate');
    Route::get('/', [\App\Http\Controllers\AdminController::class, 'index'])->name('admin.index');
    Route::get('/intelligence', [\App\Http\Controllers\AdminController::class, 'intelligence'])->name('admin.intelligence');
    Route::get('/evaluation', [\App\Http\Controllers\EvaluationController::class, 'index'])->name('evaluation.index');
    Route::get('/evaluation/template', [\App\Http\Controllers\EvaluationController::class, 'template'])->name('evaluation.template');
    Route::get('/evaluation/messages.csv', [\App\Http\Controllers\EvaluationController::class, 'messageDataset'])->name('evaluation.messages.dataset');
    Route::post('/evaluation/messages-benchmark', [\App\Http\Controllers\EvaluationController::class, 'messageBenchmark'])->middleware('throttle:3,1')->name('evaluation.messages.run');
    Route::post('/evaluation', [\App\Http\Controllers\EvaluationController::class, 'run'])->middleware('throttle:3,1')->name('evaluation.run');
    Route::get('/evaluation/{run}', [\App\Http\Controllers\EvaluationController::class, 'show'])->whereNumber('run')->name('evaluation.show');
    Route::get('/evaluation/{run}/download', [\App\Http\Controllers\EvaluationController::class, 'download'])->whereNumber('run')->name('evaluation.download');
    Route::delete('/evaluation/{run}', [\App\Http\Controllers\EvaluationController::class, 'destroy'])->whereNumber('run')->name('evaluation.destroy');
    Route::put('/users/{user}', [\App\Http\Controllers\AdminController::class, 'updateUser'])->middleware('data.reauth')->name('admin.users.update');
    Route::put('/providers/{provider}', [\App\Http\Controllers\AdminController::class, 'updateProvider'])->middleware('data.reauth')->name('admin.providers.update');
});

Route::get('/report', [\App\Http\Controllers\SafetyController::class, 'report'])->name('reports.create');
Route::post('/report', [\App\Http\Controllers\SafetyController::class, 'submitReport'])->middleware('throttle:3,10')->name('reports.store');
Route::middleware('auth')->prefix('safety')->group(function () {
    Route::get('/', [\App\Http\Controllers\SafetyController::class, 'index'])->name('safety.index');
    Route::get('/settings', [\App\Http\Controllers\SafetyController::class, 'settings'])->name('safety.settings');
    Route::put('/settings', [\App\Http\Controllers\SafetyController::class, 'saveSettings'])->name('safety.settings.save');
    Route::get('/caregiver', [\App\Http\Controllers\SafetyController::class, 'caregiver'])->name('safety.caregiver');
    Route::get('/voice', [\App\Http\Controllers\SafetyController::class, 'voice'])->name('safety.voice');
    Route::get('/phone', [\App\Http\Controllers\SafetyController::class, 'phone'])->name('safety.phone');
    Route::post('/phone', [\App\Http\Controllers\SafetyController::class, 'lookupPhone'])->middleware('throttle:15,1')->name('safety.phone.lookup');
    Route::get('/learn', [\App\Http\Controllers\SafetyController::class, 'game'])->name('safety.game');
    Route::post('/learn', [\App\Http\Controllers\SafetyController::class, 'answer'])->middleware('throttle:20,1')->name('safety.game.answer');
    Route::get('/takedown', [\App\Http\Controllers\SafetyController::class, 'takedown'])->name('safety.takedown');
    Route::post('/takedown', [\App\Http\Controllers\SafetyController::class, 'takedownDraft'])->middleware('throttle:10,1')->name('safety.takedown.draft');
    Route::get('/export', [\App\Http\Controllers\SafetyController::class, 'export'])->middleware('data.reauth')->name('safety.export');
    Route::delete('/account', [\App\Http\Controllers\SafetyController::class, 'deleteAccount'])->middleware('throttle:3,60')->name('safety.delete');
});

Route::middleware('auth')->prefix('message')->group(function () {
    Route::get('/', [\App\Http\Controllers\MessageController::class, 'index'])->name('message.index');
    Route::post('/extract', [\App\Http\Controllers\MessageController::class, 'extract'])->middleware('throttle:ocr')->name('message.extract');
    Route::post('/analyze', [\App\Http\Controllers\MessageController::class, 'analyze'])->middleware(['throttle:scans','scan.quota'])->name('message.analyze');
});

Route::middleware('auth')->prefix('profile')->group(function () {
    Route::put('/experience', [\App\Http\Controllers\ExperienceController::class, 'update'])->middleware('throttle:15,1')->name('profile.experience');
    Route::post('/language', [\App\Http\Controllers\ExperienceController::class, 'language'])->middleware('throttle:15,1')->name('profile.language');
    Route::get('/', [\App\Http\Controllers\ProfileController::class, 'index'])->name('profile.index');
    Route::get('/history.csv', [\App\Http\Controllers\ProfileController::class, 'export'])->middleware('data.reauth')->name('profile.export');
    Route::get('/scans/{scan}', [\App\Http\Controllers\ProfileController::class, 'showScan'])->whereNumber('scan')->name('profile.scan');
});

Route::middleware(['auth', 'throttle:ocr'])->group(function () {
    Route::get('/privacy/image', [\App\Http\Controllers\ImagePrivacyController::class, 'index'])->name('privacy.image');
    Route::post('/privacy/image', [\App\Http\Controllers\ImagePrivacyController::class, 'process'])->name('privacy.image.process');
});

Route::middleware('auth')->prefix('family')->group(function () {
    Route::get('/', [\App\Http\Controllers\FamilyController::class, 'index'])->name('family.index');
    Route::post('/invite', [\App\Http\Controllers\FamilyController::class, 'invite'])->middleware('throttle:10,1')->name('family.invite');
    Route::post('/{link}/accept', [\App\Http\Controllers\FamilyController::class, 'accept'])->whereNumber('link')->name('family.accept');
    Route::delete('/{link}', [\App\Http\Controllers\FamilyController::class, 'revoke'])->whereNumber('link')->name('family.revoke');
    Route::get('/alerts', [\App\Http\Controllers\FamilyController::class, 'alerts'])->name('family.alerts');
    Route::post('/alerts/read', [\App\Http\Controllers\FamilyController::class, 'read'])->name('family.read');
});

Route::middleware('auth')->prefix('cases')->group(function () {
    Route::get('/', [\App\Http\Controllers\CaseController::class, 'index'])->name('cases.index');
    Route::post('/', [\App\Http\Controllers\CaseController::class, 'store'])->middleware('throttle:10,1')->name('cases.store');
    Route::get('/{case}', [\App\Http\Controllers\CaseController::class, 'show'])->whereNumber('case')->name('cases.show');
    Route::get('/{case}/download', [\App\Http\Controllers\CaseController::class, 'download'])->whereNumber('case')->middleware('data.reauth')->name('cases.download');
    Route::delete('/{case}', [\App\Http\Controllers\CaseController::class, 'destroy'])->whereNumber('case')->name('cases.destroy');
});


Route::middleware(['auth','admin','data.reauth','throttle:admin'])->prefix('admin/content')->group(function(){
 Route::get('/',[\App\Http\Controllers\PublicContentController::class,'index'])->name('content.admin');
 Route::put('/identity',[\App\Http\Controllers\PublicContentController::class,'identity'])->name('content.identity');
 Route::post('/team',[\App\Http\Controllers\PublicContentController::class,'member'])->name('content.team.store');
 Route::put('/team/{member}',[\App\Http\Controllers\PublicContentController::class,'member'])->whereNumber('member')->name('content.team.update');
 Route::delete('/team/{member}',[\App\Http\Controllers\PublicContentController::class,'destroy'])->whereNumber('member')->name('content.team.delete');
});
