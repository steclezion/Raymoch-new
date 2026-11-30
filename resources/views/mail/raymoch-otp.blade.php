<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Verify your Raymoch email</title>
</head>
<body style="margin:0;padding:0;background:#f5efe6;color:#271b15;font-family:Inter,system-ui,-apple-system,'Segoe UI',Arial,sans-serif;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:#f5efe6;">
    <tr>
      <td align="center" style="padding:28px 14px;">
        <table role="presentation" width="560" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:560px;background:#fffdf9;border:1px solid #ded2c3;border-radius:18px;">
          <tr>
            <td style="padding:20px 24px;border-bottom:1px solid #ebe2d7;background:#fbf8f3;border-radius:18px 18px 0 0;color:#5b3825;font-size:20px;line-height:1.25;font-weight:750;">
              Raymoch
            </td>
          </tr>
          <tr>
            <td style="padding:26px 24px;">
              <p style="margin:0 0 6px;color:#746b64;font-size:12px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;">Account verification</p>
              <h1 style="margin:0 0 12px;color:#5b3825;font-size:24px;line-height:1.25;">Verify your email</h1>
              <p style="margin:0 0 18px;font-size:15px;line-height:1.6;">Enter this code on the verification screen you opened during signup. It expires in {{ $minutes }} {{ (int) $minutes === 1 ? 'minute' : 'minutes' }}.</p>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:#f4e8d6;border:1px solid #dfd2c3;border-radius:14px;">
                <tr>
                  <td align="center" style="padding:16px 12px;color:#5b3825;font-size:30px;line-height:1.3;letter-spacing:6px;font-weight:800;white-space:nowrap;">{{ $code }}</td>
                </tr>
              </table>
              <p style="margin:18px 0 0;color:#62574e;font-size:13px;line-height:1.6;">Keep this code private. If you didn’t request it, you can ignore this email.</p>
            </td>
          </tr>
          <tr>
            <td style="padding:16px 24px;border-top:1px solid #ebe2d7;color:#746b64;font-size:12px;line-height:1.6;">
              &copy; {{ date('Y') }} Raymoch<br>
              <a href="{{ url('/privacy') }}" style="color:#5b3825;">Privacy</a>
              &nbsp;&middot;&nbsp;
              <a href="{{ url('/terms') }}" style="color:#5b3825;">Terms</a>
              &nbsp;&middot;&nbsp;
              <a href="{{ url('/contact') }}" style="color:#5b3825;">Contact</a>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
