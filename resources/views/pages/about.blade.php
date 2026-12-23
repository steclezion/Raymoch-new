@extends('layouts.appshellotest')
<link href="{{ asset('css/style_entire.css')  }}" rel="stylesheet" type="text/css" id="bootstrap">
<!-- Bootstrap CSS for Section 4 African Slides -->
@section('title','Raymoch • Business Explorer')
@section('content')

  @viteReactRefresh
  @vite('resources/js/app.jsx')
<script>
  window.ROUTES = {{ Illuminate\Support\Js::from([
    'home' => url('/'),
    'explore' => route('explore.index', [], false),
    'services' => route('services', [], false),
    'insights' => route('insights', [], false),
    'customer' => route('customer', [], false),
    'pricing' => route('pricing', [], false),
    'about' => route('about', [], false),
    'howRaymochWorks' => route('footer.company.how', [], false),
    'webinarTrainingHub' => route('resources.webinar-training', [], false),
    'successStories' => route('resources.success-stories', [], false),
    'newsletter' => route('newsletters', [], false),
    'security_raymoch' => route('security_raymoch', [], false),
    'business_landing' => route('business_landing', [], false),
    'matching' => route('explore.topic.trusted-matching', [], false),
    'requestVerification' => route('verification', [], false),
    'verification' => route('explore.topic.verification', [], false),
    'incentives' => route('explore.topic.policy-incentives', [], false),
    'whitespace' => route('explore.topic.whitespace-map', [], false),
    'login' => route('login', [], false),
    'signup' => route('signup.index', [], false),
    'trial' => route('trial.page', [], false),
    'logout' => route('logout', [], false),
    'profileUpdate' => route('profile.update', [], false),
    'overview' => route('overview', [], false),
    'trustMethodology' => route('footer.company.trust', [], false),
    'partnerPrograms' => route('footer.company.partners', [], false),
    'careers' => route('footer.company.careers', [], false),
    'contact' => route('footer.company.contact', [], false),
    'forBusinesses' => route('for-businesses', [], false),
    'forInvestors' => route('for-investors', [], false),
    'businessReadiness' => route('business-readiness-guides', [], false),
    'verificationGuide' => route('verification-guide', [], false),
    'help' => route('help', [], false),
    'faqs' => route('faqs', [], false),
    'status' => route('status', [], false),
    'privacy' => route('privacy', [], false),
    'terms' => route('terms', [], false),
    'cookies' => route('cookies', [], false),
    'dataProtection' => route('data-protection', [], false),
    'accessibility' => route('accessibility', [], false),
  ]) }};
</script>
  <div id="about-root"></div>


@push('scripts')

@endpush




