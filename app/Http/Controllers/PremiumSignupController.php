<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Mail;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;
use Carbon\Carbon;

class PremiumSignupController extends Controller
{
    //
    public function sendOtp(Request $req)
    {
        $data = $req->validate([
            'first_name' => ['required', 'string', 'max:100', 'regex:/^\p{L}[\p{L}\p{M}]*\.?(?:[ ’\x27\-]\p{L}[\p{L}\p{M}]*\.?)*$/u'],
            'last_name' => ['required', 'string', 'max:100', 'regex:/^\p{L}[\p{L}\p{M}]*\.?(?:[ ’\x27\-]\p{L}[\p{L}\p{M}]*\.?)*$/u'],
            'email' => ['required', 'email', 'max:255', 'unique:users,email'],
            'display_name' => ['required', 'string', 'max:80'],
            'password' => [
                'required', 'string', 'min:8', 'confirmed',
                'regex:/^(?=.*[A-Z])(?=.*[0-9])(?=.*[^\p{L}\p{N}\s])/us',
                static function (string $attribute, mixed $value, \Closure $fail): void {
                    if (is_string($value) && strlen($value) > 72) {
                        $fail('The password must be 72 bytes or fewer.');
                    }
                },
            ],
            'phone' => ['required', 'string', 'regex:/^\+[1-9][0-9]{1,14}$/D'],
            'company_name' => ['required', 'string', 'max:191'],
            'consent' => ['accepted'],
            'plan' => ['required', 'in:premium'],
        ]);

        $phoneUtil = \libphonenumber\PhoneNumberUtil::getInstance();
        try {
            $phone = $phoneUtil->parse($data['phone'], null);
        } catch (\libphonenumber\NumberParseException) {
            $phone = null;
        }

        if (! $phone || ! $phoneUtil->isValidNumber($phone)) {
            throw \Illuminate\Validation\ValidationException::withMessages([
                'phone' => 'Enter a valid international phone number.',
            ]);
        }

        $data['phone'] = $phoneUtil->format($phone, \libphonenumber\PhoneNumberFormat::E164);

        // Insert only new signups. An existing email is rejected by validation.
        DB::table('users')->insert(
            [
                'email' => $data['email'],
                'name' => $data['first_name'].' '.$data['last_name'],
                'first_name' => $data['first_name'],
                'last_name' => $data['last_name'],
                'phone' => $data['phone'],
                'display_name' => $data['display_name'],
                'company_name' => $data['company_name'],
                // Hash later upon finalization; keep temp salted hash or encrypted blob if you prefer.
                'password' => bcrypt($data['password']), // or encrypt() if you want to re-hash final
                'consent' => $data['consent'] ? 1 : 0,
                'plan' => 'premium',
                'updated_at' => now(),
                'created_at' => now()
            ]
        );

        // create code
        $code = random_int(100000, 999999);
        $expiresAt = Carbon::now()->addMinutes(5);

        DB::table('email_verifications')->updateOrInsert(
            ['email' => $data['email'], 'purpose' => 'premium_signup'],
            ['code' => (string)$code, 'expires_at' => $expiresAt, 'created_at' => now(), 'updated_at' => now()]
        );

        // send email (stub)
        try {
            Mail::to($data['email'])->send(new \App\Mail\OtpCodeMail($code));
        } catch (\Throwable $e) {
            return response()->json(['ok' => false, 'message' => 'Failed to send email'], 500);
        }

        return response()->json(['ok' => true, 'expires' => $expiresAt->toIso8601String()]);
    }

    public function verifyOtp(Request $req)
    {
        $req->validate(['email' => 'required|email', 'code' => 'required|string|size:6']);

        $row = DB::table('email_verifications')
            ->where('email', $req->email)
            ->where('purpose', 'premium_signup')
            ->first();

        if (!$row || $row->code !== $req->code) {
            return response()->json(['ok' => false, 'message' => 'Invalid code'], 422);
        }
        if (Carbon::parse($row->expires_at)->isPast()) {
            return response()->json(['ok' => false, 'message' => 'Code expired'], 410);
        }

        // mark verified flag on premium_signups
        DB::table('users')->where('email', $req->email)->update(['is_verified' => 1, 'updated_at' => now()]);

        return response()->json(['ok' => true]);
    }
}
