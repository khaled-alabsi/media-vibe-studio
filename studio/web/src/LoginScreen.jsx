// The login screen: the form on the left, and on a wide screen the studio's stage on the right. A login lasts a month in
// this browser, so closing the page never logs anyone out.
import {useState} from "react";
import {Button, Stack, Text, TextInput, Title} from "@mantine/core";
import * as api from "./api_client.js";
import {ColorSchemeMenu} from "./ColorSchemeMenu.jsx";
import {Logo, LogoMark} from "./Logo.jsx";

export function LoginScreen({onLogIn}) {
  const [user, setUser] = useState("");
  const [password, setPassword] = useState("");
  const [problem, setProblem] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    try {
      await api.logIn(user.trim(), password);
      onLogIn();
    } catch (error) {
      setProblem(error.message);
    }
  };

  return (
    <main className="login-page">
      <div className="login-side">
        <div className="login-top">
          <Logo size={48} />
          <ColorSchemeMenu />
        </div>
        <form className="login-form" onSubmit={submit}>
          <Stack gap="sm">
            <Title order={2} size="h3">Log in</Title>
            <TextInput label="User name" aria-label="User name" name="username" value={user} required autoComplete="username"
                       autoCapitalize="none" onChange={(event) => setUser(event.currentTarget.value)} />
            <TextInput label="Password" aria-label="Password" name="password" type="password" value={password} required
                       autoComplete="current-password" onChange={(event) => setPassword(event.currentTarget.value)} />
            <Button type="submit" disabled={!user.trim() || !password}>Log in</Button>
            {problem && <Text c="red" role="alert">{problem}</Text>}
          </Stack>
        </form>
      </div>
      <div className="login-stage on-stage" aria-hidden="true" data-testid="login-stage">
        <div className="login-frame">
          <LogoMark size={96} />
        </div>
      </div>
    </main>
  );
}
