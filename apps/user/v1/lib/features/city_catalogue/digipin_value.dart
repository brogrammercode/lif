import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:user/components/ui/app_error_snackbar.dart';
import 'package:user/components/ui/solid_ui.dart';

class DigipinValue extends StatefulWidget {
  const DigipinValue(this.code, {super.key, this.copyable = false});

  final String code;
  final bool copyable;

  @override
  State<DigipinValue> createState() => _DigipinValueState();
}

class _DigipinValueState extends State<DigipinValue> {
  String? _copiedCode;

  @override
  Widget build(BuildContext context) => Wrap(
    crossAxisAlignment: WrapCrossAlignment.center,
    spacing: 6,
    children: [
      Image.asset(
        'assets/images/digipin.png',
        height: 12,
        semanticLabel: 'DIGIPIN',
      ),
      Text(
        widget.code,
        style: const TextStyle(
          fontSize: 12,
          color: RideTokens.ink,
          letterSpacing: .5,
        ),
      ),
      if (widget.copyable)
        IconButton(
          tooltip: _copiedCode == widget.code
              ? 'DIGIPIN copied'
              : 'Copy DIGIPIN',
          iconSize: 16,
          visualDensity: VisualDensity.compact,
          onPressed: () async {
            try {
              final code = widget.code;
              await Clipboard.setData(ClipboardData(text: code));
              if (mounted) setState(() => _copiedCode = code);
            } catch (_) {
              if (context.mounted) {
                showAppError(context, 'Could not copy the DIGIPIN.');
              }
            }
          },
          icon: Icon(
            _copiedCode == widget.code ? Icons.check : Icons.copy_outlined,
          ),
        ),
    ],
  );
}
