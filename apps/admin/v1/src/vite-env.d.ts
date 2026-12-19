import "vite/client";

interface GoogleIdentity {
  accounts: {
    id: {
      initialize(options: {
        client_id: string;
        auto_select?: boolean;
        ux_mode: "redirect";
        login_uri: string;
      }): void;
      renderButton(
        element: HTMLElement,
        options: {
          theme: string;
          size: string;
          width: number;
          text: string;
          shape: string;
          click_listener?: () => void;
        },
      ): void;
      disableAutoSelect(): void;
    };
  };
}
declare global {
  interface Window {
    google?: GoogleIdentity;
  }
}
