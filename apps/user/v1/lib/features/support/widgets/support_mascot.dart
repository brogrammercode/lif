import 'package:flutter/material.dart';

class SupportMascot extends StatelessWidget {
  final double size;
  const SupportMascot({super.key, this.size = 24});

  @override
  Widget build(BuildContext context) => SizedBox.square(
    dimension: size,
    child: FittedBox(
      child: ClipRect(
        child: Align(
          widthFactor: .36,
          heightFactor: .48,
          child: Image.asset(
            'assets/images/support-mascot.png',
            width: 127,
            height: 123.9,
            excludeFromSemantics: true,
          ),
        ),
      ),
    ),
  );
}
