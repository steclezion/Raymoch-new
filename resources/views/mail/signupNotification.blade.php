<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ $messageTitle }}</title>
</head>
<body style="margin:0;padding:0;background:#f5efe6;color:#271b15;font-family:Inter,system-ui,-apple-system,'Segoe UI',Arial,sans-serif;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:#f5efe6;">
    <tr>
      <td align="center" style="padding:28px 14px;">
        <table role="presentation" width="560" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:560px;background:#fffdf9;border:1px solid #ded2c3;border-radius:18px;">
          <tr>
            <td style="padding:20px 24px;border-bottom:1px solid #ebe2d7;background:#fbf8f3;border-radius:18px 18px 0 0;">
              <div style="color:#5b3825;font-size:20px;line-height:1.25;font-weight:750;">Raymoch</div>
              <div style="margin-top:4px;color:#746b64;font-size:13px;line-height:1.5;">Redefining African Potential</div>
            </td>
          </tr>
          <tr>
            <td style="padding:26px 24px;">
              <h1 style="margin:0 0 14px;color:#5b3825;font-size:24px;line-height:1.25;">{{ $messageTitle }}</h1>
              <p style="margin:0 0 8px;font-size:15px;line-height:1.6;">Hi <strong>{{ $name }}</strong>,</p>
              <p style="margin:0 0 18px;font-size:15px;line-height:1.6;">{{ $messageBody }}</p>
              <table role="presentation" cellspacing="0" cellpadding="0" border="0">
                <tr>
                  <td bgcolor="#5b3825" style="border-radius:12px;">
                    <a href="{{ $ctaUrl }}" style="display:inline-block;padding:12px 18px;color:#ffffff;font-size:14px;font-weight:750;line-height:1.5;text-decoration:none;">{{ $ctaText }}</a>
                  </td>
                </tr>
              </table>
              <p style="margin:18px 0 0;color:#62574e;font-size:13px;line-height:1.6;">{{ $footerNote }}</p>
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
