import { createApp } from 'vue';
import { createPinia } from 'pinia';
import { Alert, Button, Collapse, Drawer, Empty, Form, Input, Layout, List, Menu, Modal, Popconfirm, Skeleton, Tag, Upload } from 'ant-design-vue';
import 'ant-design-vue/dist/reset.css';

import App from './App.vue';
import router from './router';
import './styles.css';

const app = createApp(App);

app.use(createPinia());
app.use(router);
[
  Alert,
  Button,
  Collapse,
  Drawer,
  Empty,
  Form,
  Input,
  Layout,
  List,
  Menu,
  Modal,
  Popconfirm,
  Skeleton,
  Tag,
  Upload,
].forEach((component) => {
  app.use(component);
});
app.mount('#app');
