import { createApp } from 'vue';
import { createPinia } from 'pinia';
import Alert from 'ant-design-vue/es/alert';
import Button from 'ant-design-vue/es/button';
import Collapse from 'ant-design-vue/es/collapse';
import Drawer from 'ant-design-vue/es/drawer';
import Empty from 'ant-design-vue/es/empty';
import Form from 'ant-design-vue/es/form';
import Input from 'ant-design-vue/es/input';
import Layout from 'ant-design-vue/es/layout';
import List from 'ant-design-vue/es/list';
import Menu from 'ant-design-vue/es/menu';
import Modal from 'ant-design-vue/es/modal';
import Popconfirm from 'ant-design-vue/es/popconfirm';
import Skeleton from 'ant-design-vue/es/skeleton';
import Tag from 'ant-design-vue/es/tag';
import Upload from 'ant-design-vue/es/upload';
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
